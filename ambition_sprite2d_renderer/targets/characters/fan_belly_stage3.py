"""Great Fan Belly: massive layered scarlet crown, cascading shoulder membranes and heavy clawed forelimbs.

Final-stage independent procedural character. Earlier forms are not modified.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import random
import sys

import numpy as np
from PIL import Image

from ...authoring.facing_rows import FacingRows
from ...authoring.part_flipbook import publish_rig_flipbook
from ._grotesque_great_scene import GrowthScene as PartScene, SCALE, great_density, held, turn
from ...authoring.rig import frame_phase, smoothstep, smooth_track, yaw_camera, two_bone_ik_spatial
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ._grotesque_arrival import arrival_source

TARGET_NAME = 'fan_belly_stage3'
LOGICAL_SIZE = (420, 330)
LOGICAL_CX, LOGICAL_GROUND = 210.0, 312.0
FRAME_SIZE = tuple(v*5//3 for v in LOGICAL_SIZE)
CX, GROUND = LOGICAL_CX*SCALE, LOGICAL_GROUND*SCALE
# Flexible frill is ornamental, not part of the collision footprint.
BODY_BOX = tuple(round(v*SCALE) for v in (111, 171, 309, 313))
SIDE_YAW = 45.
TURN_YAWS = tuple(-SIDE_YAW + 2*SIDE_YAW*i/8 for i in range(9))
BASE_ROWS = [('idle',16,90),('walk',16,130),('talk',20,75),
             ('front_idle',16,90),('front_talk',20,75),('profile_idle',16,90),
             ('back_idle',16,90),('turnaround',9,65),('call',20,75),
             ('notice',12,65),('hit',10,55),('transform',20,70),
             ('death',16,65),('death_idle',4,150)]
FACING = FacingRows.from_animations({r:{'frames':n,'duration_ms':ms}
                                    for r,n,ms in BASE_ROWS},None,alternate=True)
ROWS = FACING.rows()
MIRROR_OF = FACING.mirror_of
LOOPS = {'idle','walk','talk','front_idle','front_talk','profile_idle','back_idle','death_idle'}
TWEENS = []
GAIT = Gait(stride=34.,stance=.73,lift=8.,swing='cosine')

INK = '#50332d'
FUR = '#a36746'; FUR_DARK = '#70402f'; FUR_LIGHT = '#bd8259'
BELLY = '#eec28b'; BELLY_LIGHT = '#f6d49d'; BELLY_DARK = '#d7a674'
FACE = '#e8ba7c'; FACE_LIGHT = '#ffe0a3'; FACE_SHADE = '#c58e58'
MEMBRANE = '#f5cc8b'; MEMBRANE_LIGHT = '#ffe8b8'; MEMBRANE_DARK = '#d6a878'
CORAL = '#b93e4d'; CORAL_LIGHT = '#f37c65'; CORAL_DARK = '#843341'
SPOT = '#bc5c53'; MOUTH = '#482630'; MOUTH_LIGHT = '#773c43'
TONGUE = '#d57577'; TONGUE_DARK = '#a44e58'; TOOTH = '#fff0c4'
EYE = '#2b211f'

ACTOR_METADATA = {
    'actor':{'character_id':TARGET_NAME,'display_name':'Fan Belly (Stage III)'},
    'body':{'body_plan':'Biped','body_kind':'Large','mass_class':'Heavy',
            'traits':['grotesque','magical','stage_3','radial_frill','great_frill'],'locomotion_hint':'Walk'},
    'capabilities':{'traversal':{'walk':True,'door_access':['public']},
                    'interactions':{'talk':True,'open_doors':['public']}},
    'brain':{'default_preset':'patrol_peaceful'},'actions':{'default_preset':'peaceful'},
    'visual':{'default_pose':'idle','portrait':{'animation':'front_idle','frame':0,
        'face_guide':{'center':{'x':CX,'y':GROUND-131.*SCALE},'size':{'w':172.*SCALE,'h':156.*SCALE},
                      'source_size':{'w':FRAME_SIZE[0],'h':FRAME_SIZE[1]}}}},
    'tags':['magical','grotesque'],
    'authoring_description':'Great Fan Belly: massive layered scarlet crown, cascading shoulder membranes and heavy clawed forelimbs.',
    'animation_bindings':{key:{'animation':row,'events':[]} for key,row in {
        'default':'idle','locomotion.walk':'walk','locomotion.turnaround':'turnaround',
        'interaction.talk':'talk','combat.hurt':'hit','combat.death':'death'}.items()},
}


@dataclass(frozen=True)
class Pose:
    cycle:float=0.
    stride:float=0.
    bob:float=0.
    sway:float=0.
    gape:float=.60
    blink:float=0.
    spread:float=0.
    gesture:float=0.
    dead:float=0.


SPEECH=[(0,.61),(.07,.89),(.14,.15),(.23,.98),(.35,.42),(.45,.84),
        (.53,.13),(.63,1.),(.74,.28),(.85,.81),(1,.61)]


def pose(row,i,n):
    if row=='transform':row,i,n=arrival_source(i,n,'call',20,10)
    t=frame_phase(i,n,row in LOOPS); a=math.tau*t
    blink={11:.6,12:1.,13:.6}.get(i,0.)
    if row in ('idle','front_idle','profile_idle','back_idle'):
        return Pose(t,bob=.65*math.sin(a),sway=.5*math.sin(a),gape=.61+.035*math.sin(a),blink=blink)
    if row=='walk':
        return Pose(t,1.,-1.45*(1.-math.cos(2*a)),.85*math.sin(a),.61+.09*abs(math.sin(a)),spread=.10*math.sin(a))
    if row in ('talk','front_talk'):
        m=smooth_track(t,SPEECH)
        # The frill follows the larger expressive motion rather than
        # snapping open and shut on individual mouth phonemes.
        envelope=sum(w*smooth_track((t-d)%1.,SPEECH) for d,w in
                     ((.025,.26),(.065,.34),(.11,.25),(.16,.15)))
        return Pose(t,bob=-1.4*m,sway=.55*math.sin(a),gape=m,blink=blink,
                    spread=.12+.26*envelope,gesture=.32*m)
    if row=='turnaround':return Pose()
    if row=='call':
        k=smooth_track(t,[(0,0),(.16,.25),(.38,1),(.72,1),(1,0)])
        return Pose(t,bob=-4*k,sway=.55*math.sin(a),gape=.61+.39*k,spread=k,gesture=k,blink=.6*k)
    if row=='notice':
        k=math.sin(math.pi*t)
        return Pose(t,bob=-3*k,gape=.61-.36*k,spread=.6*k,gesture=.45*k)
    if row=='hit':
        k=math.sin(math.pi*t)
        return Pose(t,bob=3*k,sway=-2*k,gape=.61+.27*k,blink=k,spread=-.55*k)
    if row in ('death','death_idle'):
        k=1. if row=='death_idle' else smoothstep(t)
        return Pose(t,gape=.61-.49*k,blink=k,spread=-.9*k,dead=k)
    raise ValueError(row)


def shape(c,points,fill,edge=INK,w=1.35):
    c.spline_polygon(points,fill,edge,w,steps=6)


def mix(a,b,t):return a+(b-a)*t


def camera(yaw,p):
    P,depth=yaw_camera(yaw,LOGICAL_CX,depth_to_y=.075)
    def Q(q):
        x,y,z=q
        return P((x*(1+.15*p.dead),LOGICAL_GROUND+y*(1-.48*p.dead)+p.bob,z))
    return Q,depth


def head_center(p):return (p.sway,-101.,37.)


# Fan lobes are separate appendages. The same local membrane coordinate
# map is used for contour, distal coral band, veins and freckles. A small
# rearward cup keeps the fan dimensional in a side view.
# Outer crown and shorter, forward-set shoulder frill.
# Two nested crowns and a separate shoulder mantle. The outer row
# extends backward in depth, while the lower inner lobes cup the skull.
OUTER_COUNT=15
CROWN_COUNT=23
FAN_ANGLES=(-154,-135,-114,-93,-70,-47,-24,-6,14,35,56,76,96,117,140,
            -132,-96,-59,-24,18,52,91,130,-164,-141,-117,-95,95,117,141,164)
FAN_LENGTHS=(78,104,132,143,147,139,134,136,130,139,144,145,137,116,92,
             63,77,86,91,89,84,77,64,48,61,72,68,68,72,61,48)
FAN_WIDTHS=(28.,32.,34.,37.,36.,34.,32.,30.,32.,34.,36.,37.,35.,34.,29.,
            24.,26.,27.,24.,24.,27.,26.,24.,20.,24.,27.,26.,26.,27.,24.,20.)
# Outline in (transverse fraction, radial fraction), with a scalloped rim.
LOBE_OUTLINE=[(-.20,0),(-.60,.14),(-.91,.40),(-1.,.68),(-.84,.86),
              (-.59,.91),(-.39,.87),(-.31,.99),(-.06,.94),(.20,1.03),
              (.46,.94),(.64,.89),(.85,.84),(1.,.65),(.94,.40),(.64,.16),(.20,0)]
TIP_OUTLINE=LOBE_OUTLINE[3:14]


def fan_point(j,u,v,spread,flex):
    rest=math.radians(FAN_ANGLES[j])
    a=rest*(1+.030*spread)+math.radians(flex)*(.08+.92*v*v)
    r=(5. if j>=CROWN_COUNT else 11. if j>=OUTER_COUNT else 17.)+FAN_LENGTHS[j]*v
    w=FAN_WIDTHS[j]
    # The mature frill is swept back in a continuous crest, with the
    # lower lobes cascading down the shoulders. Distal tips curl gently
    # rather than pivoting as whole rigid paddles.
    sweep=math.sin(rest)
    curl=(15.5*sweep+5.6*math.sin(j*1.7))*v**2.3
    x=r*math.sin(a)+(u*w+curl)*math.cos(a)
    y=-r*math.cos(a)+(u*w+curl)*math.sin(a)
    if j>=CROWN_COUNT:
        # Low, back-swept shoulder fins form a shaggy mantle rather than
        # a second flat halo. Their free tips hang close to the flanks.
        y+=13.*v**2
        z=-12.-v*38.+14.*v**3
    elif j>=OUTER_COUNT:
        # Inner lobes surround the cheek and curl towards the viewer in
        # profile. Their curvature and offset distinguish the two layers.
        z=-7.-v*(12.+15.*abs(math.sin(rest)))+14.*v**3
        y+=9.*v**4
    else:
        z=-29.-v*(44.+58.*abs(math.sin(rest))+16.*max(0.,math.cos(rest)))+14.*v**3
        y+=27.0*v**4*abs(sweep)+9.*v**3*math.sin(j*1.2)
    # IMPORTANT: no sign(a) in this expression. The old central lobe
    # switched its entire cross-section handedness as flex crossed zero.
    # A smooth, fixed roll at the authored resting angle has no seam at 0.
    roll=-.94*math.sin(rest)-.23*math.cos(rest)
    z+=u*w*roll+4.*math.sin(math.pi*v)+v*v*flex*.38

    # Hanging tips remain clear of the supporting feet.
    limit=52. if j>=CROWN_COUNT else 77.
    threshold=limit-24.
    if y>threshold:y=threshold+24.*math.tanh((y-threshold)/24.)
    return (x,y,z)


def fan_root(j,p):
    if j<CROWN_COUNT:
        x,y,z=head_center(p);return (x,y,z-6.) if j>=OUTER_COUNT else (x,y,z-18.)
    side=-1. if FAN_ANGLES[j]<0 else 1.
    return (side*49.,-75.,-24.)

def draw_fan(c,p,yaw,Q,depth,back=False,indices=range(CROWN_COUNT)):
    # A coherent, lagged wave through the flexible distal tips. The
    # roots stay attached and the overlap order is fixed for each view.
    # Each lobe is drawn at a held spread and flex, and turned by the rest.
    # No independent per-frame noise or depth-sort popping.
    spread=held(p.spread,.25)
    a=math.tau*p.cycle
    flexes=[]
    for j in range(len(FAN_ANGLES)):
        d=FAN_ANGLES[j]/156.
        wave=(.40*math.sin(a-.55)+p.stride*(1.55*math.sin(a-.65-.30*d)
              +.65*math.sin(2*a-.85-abs(d)*.55)))
        wave+=p.spread*.55*d*math.sin(a-.35)
        flexes.append(wave)
    def moving(j,u,v):
        x,y,z=fan_point(j,u,v,p.spread,flexes[j]);hx,hy,hz=fan_root(j,p);return (hx+x,hy+y,hz+z)
    def world(j,u,v):
        x,y,z=fan_point(j,u,v,spread,held(flexes[j],2.));hx,hy,hz=fan_root(j,p);return (hx+x,hy+y,hz+z)
    def rest_depth(j):
        x,y,z=fan_point(j,0,.65,0.,0.);hx,hy,hz=fan_root(j,Pose())
        return depth((hx+x,hy+y,hz+z))
    order=sorted(indices,key=lambda j:(0 if j<OUTER_COUNT else 1,rest_depth(j)))
    for j in order:
        at=Q(world(j,0,0));name=f'fan_lobe_{j:02d}'
        key=('lobe',j,yaw,spread,held(flexes[j],2.),round(p.dead,3),back)
        root=Q(moving(j,0,0))
        tip,drawn=Q(moving(j,0,.85)),Q(world(j,0,.85))
        degrees=turn(root,tip,(drawn[0]-at[0]+root[0],drawn[1]-at[1]+root[1]))
        with c.part(name,at=root,degrees=degrees,parent='head' if j<CROWN_COUNT else 'body',key=key):
            if c.cached:continue
            # Stable paint handedness across the flex cycle.
            def rest(u,v):return Q(fan_point(j,u,v,0.,0.))
            ref0=rest(0,.45);ref1=rest(0,.55);refe=rest(1,.5);refc=rest(0,.5)
            orientation=(refe[0]-refc[0])*(-(ref1[1]-ref0[1]))+(refe[1]-refc[1])*(ref1[0]-ref0[0])
            def P(u,v):
                x,y=Q(world(j,u,v))
                # A lobe has flesh thickness as well as planar width.
                # Project the cross section as an ellipse so an edge-on
                # lobe reads as a soft rounded rim rather than a blade.
                q0=Q(world(j,0,max(0,v-.015)));q1=Q(world(j,0,min(1,v+.015)))
                dx,dy=q1[0]-q0[0],q1[1]-q0[1];ll=max(.001,math.hypot(dx,dy));nx,ny=-dy/ll,dx/ll
                center=Q(world(j,0,v));edge=Q(world(j,1,v))
                signed=(edge[0]-center[0])*nx+(edge[1]-center[1])*ny
                thick=6.6*(.72+.28*math.sin(math.pi*v))
                extra=math.copysign(math.hypot(signed,thick),orientation)-signed
                return (x-at[0]+u*nx*extra,y-at[1]+u*ny*extra)
            def S(uv,fill,edge=None,w=1):shape(c,[P(*q) for q in uv],fill,edge,w)
            # Edge thickness is actual projected material, not a hairline
            # decal. The local leaf width is partially cupped in depth.
            S(LOBE_OUTLINE,MEMBRANE_DARK if back or OUTER_COUNT<=j<CROWN_COUNT else MEMBRANE,INK,1.25)
            S([(-.16,.055),(-.55,.18),(-.79,.41),(-.83,.67),(-.65,.87),(-.30,.94),
               (-.16,.70),(-.25,.42),(-.11,.15)],MEMBRANE_LIGHT if not back else MEMBRANE)
            S([(0,.05),(.44,.19),(.80,.47),(.89,.69),(.68,.90),(.32,.95),
               (.32,.68),(.22,.42),(.10,.15)],MEMBRANE_DARK)
            # Mottled red distal rim and a soft transition, attached to the
            # same coordinates as the scallops. The outline remains clean.
            band=[(-.95,.72)]+TIP_OUTLINE[1:]+[(.91,.72),(.72,.77),(.48,.73),(.22,.77),(-.05,.75),(-.29,.79),(-.56,.74),(-.78,.78)]
            S(band,CORAL_DARK if back or OUTER_COUNT<=j<CROWN_COUNT else CORAL)
            if j>=CROWN_COUNT:
                S([(-.83,.40),(-.96,.67),(-.70,.86),(-.31,.88),(.06,.70),(.72,.70),(.94,.47),(.56,.38),(.21,.53),(-.27,.49)],CORAL_DARK if back else CORAL)
            c.spline_line([P(-.74,.80),P(-.43,.85),P(-.08,.83),P(.33,.86),P(.70,.80)],CORAL_DARK,.85,steps=5)
            S([(-.77,.83),(-.63,.94),(-.40,.955),(-.15,.955),(.15,.967),(.43,.95),(.66,.91),(.80,.84),(.56,.85),(.25,.89),(-.07,.86),(-.35,.89)],CORAL if back else CORAL_LIGHT)
            c.spline_line([P(0,.05),P(-.06,.28),P(.02,.52),P(.06,.72)],'#a77a55',1.7,steps=5)
            c.spline_line([P(-.12,.12),P(-.15,.32),P(-.08,.52),P(-.05,.69)],'#ffe8bb',1.0,steps=5)
            for s in (-1,1):
                c.spline_line([P(0,.20),P(s*.40,.39),P(s*.69,.61)],'#c7a078',.7,steps=5)
            rng=random.Random(103+j*29)
            # The flecks are small spots on the membrane, not hovering dots.
            for k in range(20):
                v=rng.uniform(.28,.83);u=rng.uniform(-.66,.66);r=rng.uniform(.65,1.6)
                xy=P(u,v)
                rx=r*max(.35,abs(math.cos(math.radians(yaw))))
                c.oval(xy,rx,r*.8,SPOT if not back else CORAL_DARK,None,angle=FAN_ANGLES[j]*.29)
            c.spline_line([P(*q) for q in LOBE_OUTLINE+[LOBE_OUTLINE[0]]],INK,1.05,steps=5)


BODY_RINGS=[(-102,8,10,0),(-96,22,19,0),(-82,30,25,-2),(-65,39,31,-3),
            (-47,46,36,-3),(-35,45,35,-3),(-25,38,29,-2),(-18,27,20,-1),
            (-14,14,11,0),(-12,1,1,0)]
BODY_RINGS=[(y,rx*(1.80 if y< -55 else 1.74),rz*1.60,z+3.) for y,rx,rz,z in BODY_RINGS]
# Cream fur starts high under the jaw and wraps around the lower abdomen.
# Values are half widths in surface longitude, NOT screen-space radii.
BELLY_PROFILE=[(-102,.12),(-94,.48),(-85,.76),(-73,1.00),(-57,1.12),
               (-41,1.20),(-29,1.28),(-20,1.39),(-12,1.52)]


def ring_at(y):
    for i,(y0,*a) in enumerate(BODY_RINGS[:-1]):
        y1,*b=BODY_RINGS[i+1]
        if y<=y1:
            # Monotone, slope-limited Hermite interpolation maintains the
            # original volume without adding a separate belly bulge.
            t=max(0.,min(1.,(y-y0)/(y1-y0)));h=y1-y0
            yprev,*prev=BODY_RINGS[max(0,i-1)]
            ynext,*nxt=BODY_RINGS[min(len(BODY_RINGS)-1,i+2)]
            def slope(d0,d1):
                return 2*d0*d1/(d0+d1) if d0*d1>0 else 0.
            out=[]
            for j in range(3):
                d=(b[j]-a[j])/h
                m0=slope((a[j]-prev[j])/max(.001,y0-yprev),d) if i else d
                m1=slope(d,(nxt[j]-b[j])/max(.001,ynext-y1)) if i+2<len(BODY_RINGS) else d
                out.append((2*t**3-3*t*t+1)*a[j]+(t**3-2*t*t+t)*h*m0+
                           (-2*t**3+3*t*t)*b[j]+(t**3-t*t)*h*m1)
            return tuple(out)
    return tuple(BODY_RINGS[-1][1:])


def surface(y,a):
    rx,rz,z=ring_at(y)
    return (rx*math.sin(a),y,z+rz*math.cos(a))


def belly_half_width(y):
    for (lo,a),(hi,b) in zip(BELLY_PROFILE,BELLY_PROFILE[1:]):
        if y<=hi:return mix(a,b,smoothstep(max(0.,min(1.,(y-lo)/(hi-lo)))))
    return BELLY_PROFILE[-1][1]


def visible_arc(y,yaw):
    rx,rz,_=ring_at(y);a=math.radians(yaw)
    center=math.atan2(-rz*math.sin(a),rx*math.cos(a))
    return center-math.pi/2,center+math.pi/2


def body_silhouette(Q,yaw,ys):
    left=[];right=[]
    for y in ys:
        lo,hi=visible_arc(y,yaw)
        l,r=sorted((Q(surface(y,lo)),Q(surface(y,hi))),key=lambda q:q[0])
        left.append(l);right.append(r)
    return left,right


def draw_body(c,p,yaw,Q,depth):
    at=Q((0,-48,0))
    with c.part('body',at=at,key=('body',yaw,round(p.dead,3))):
        if c.cached:return
        def L(q):return (q[0]-at[0],q[1]-at[1])
        ys=[mix(BODY_RINGS[0][0],BODY_RINGS[-1][0],i/60) for i in range(61)]
        left,right=body_silhouette(Q,yaw,ys)
        outline=[L(q) for q in left+right[::-1]]
        c.poly(outline,FUR,None)
        # Clip each material boundary to the visible angular interval of
        # the SAME torso surface. At profile the cream reaches the front
        # silhouette; it never draws an oval in front of the body.
        def paint_patch(color):
            a_side=[];b_side=[]
            for y in ys:
                w=belly_half_width(y)
                # Slightly scalloped hairline; taper irregularity at neck.
                rag=.032*math.sin((y+92)*.63)+.017*math.sin((y+91)*1.71)
                lo,hi=visible_arc(y,yaw)
                # Adjacent periodic intervals handle the rear half of the turn.
                for k in (-1,0,1):
                    base=math.tau*k
                    aa=max(lo,base-w+rag);bb=min(hi,base+w+rag*.65)
                    if aa<=bb:
                        a_side.append(L(Q(surface(y,aa))));b_side.append(L(Q(surface(y,bb))))
                        break
            if len(a_side)>2:c.poly(a_side+b_side[::-1],color,None)
        paint_patch(BELLY)
        # Deterministic freckles live in body (y, longitude) coordinates.
        # Project the entire irregular mark, including its foreshortening.
        rng=random.Random(764)
        for k in range(46):
            y=rng.uniform(-89,-20);w=belly_half_width(y);a=rng.uniform(-.89,.89)*w
            r=rng.uniform(.85,2.6);rx,_,_=ring_at(y)
            angles=[math.tau*i/7 for i in range(7)]
            coords=[];lo,hi=visible_arc(y,yaw)
            for ang in angles:
                jitter=rng.uniform(.77,1.20)
                yy=y+r*.86*jitter*math.sin(ang);aa=a+r*jitter*math.cos(ang)/rx
                coords.append((yy,aa))
            # Do not paint a mark around the far side of the surface.
            if not all(any(l+.025<aa+math.tau*k<h-.025 for k in (-1,0,1))
                       for yy,aa in coords for l,h in (visible_arc(yy,yaw),)):continue
            if not all(abs(aa)<belly_half_width(yy)-.035 for yy,aa in coords):continue
            c.poly([L(Q(surface(yy,aa))) for yy,aa in coords],
                   '#b98055' if k%4 else '#ca9563',None)
        # Fur tufts belong to the same anatomical material coordinates;
        # use a few pale flecks on the boundary so the marking reads as fur.
        rng=random.Random(211)
        for k in range(90):
            y=rng.uniform(-90,-18);a=rng.uniform(-math.pi,math.pi)
            lo,hi=visible_arc(y,yaw)
            if not any(lo+.14<a+math.tau*j<hi-.14 for j in (-1,0,1)):continue
            w=belly_half_width(y);cream=abs(a)<w
            if cream and k%3:continue
            d=rng.uniform(1.1,2.8);da=rng.uniform(-.05,.05)
            points=[L(Q(surface(y-d,a-da))),L(Q(surface(y,a))),L(Q(surface(y+d,a+da*.7))) ]
            c.spline_line(points,('#cb9864' if cream else FUR_LIGHT if k%3==0 else '#895033'),.68,steps=3)
        # One light field for both coat colors and their freckles. Shade
        # the existing local raster, retaining its exact silhouette/alpha.
        # This describes body volume rather than a rim around the marking.
        image=c.local.image;box=image.getbbox()
        if box:
            pixels=np.asarray(image.crop(box)).copy()
            xx=(np.arange(box[0],box[2])+.5)/c.s-c.center[0]
            yy=(np.arange(box[1],box[3])+.5)/c.s-c.center[1]
            lx=np.interp(yy,[L(q)[1] for q in left],[L(q)[0] for q in left])
            rx=np.interp(yy,[L(q)[1] for q in right],[L(q)[0] for q in right])
            u=np.clip((xx[None,:]-(lx+rx)[:,None]*.5)/np.maximum(1.,(rx-lx)[:,None]*.5),-1.,1.)
            v=np.clip((yy-L(left[0])[1])/max(1.,L(left[-1])[1]-L(left[0])[1]),0.,1.)[:,None]
            normal=np.sqrt(np.maximum(0.,1.-u*u))
            light=.80+.24*normal-.075*u+.075*(1.-v)-.075*v**3
            # Gentle neck occlusion and lower abdominal shadow.
            light-=.07*np.exp(-((v-.04)/.12)**2)
            pixels[:,:,:3]=np.clip(np.rint(pixels[:,:,:3]*light[:,:,None]),0,255).astype(np.uint8)
            image.paste(Image.fromarray(pixels),box[:2])
        c.line(outline+outline[:1],INK,1.45)


def segment(c,name,a,b,r0,r1,parent,far):
    dx,dy=b[0]-a[0],b[1]-a[1];length=max(.2,math.hypot(dx,dy))
    angle=math.degrees(math.atan2(dy,dx));L=round(length*4)/4
    with c.part(name,at=a,degrees=angle,parent=parent,key=('segment',name,L,r0,r1,far)):
        if c.cached:return
        shape(c,[(-r0*.65,-r0*.76),(L*.34,-mix(r0,r1,.34)),(L,-r1),
                 (L+r1*.55,0),(L,r1),(L*.34,mix(r0,r1,.34)),(-r0*.65,r0*.76),(-r0,0)],
              FUR_DARK if far else FUR,INK,1.25)
        shape(c,[(-r0*.4,-r0*.6),(L*.35,-mix(r0,r1,.35)*.80),(L,-r1*.55),
                 (L*.78,-r1*.14),(L*.25,-r0*.18),(-r0*.45,-r0*.14)],FUR if far else FUR_LIGHT,None)
        for u in (.27,.55,.78):
            rr=mix(r0,r1,u)
            c.spline_line([(L*u,-rr*.27),(L*u+1.,-.2*rr),(L*u+2.,.12*rr)],FUR_DARK,.7,steps=3)


def draw_leg(c,p,yaw,Q,side,far):
    name=('left' if side<0 else 'right')+'_leg'
    step,lift=GAIT.foot_offset(p.cycle,0 if side<0 else .5)
    hip=(side*46.,-31.,-9.)
    goal=(side*(50.+6*p.dead),-5.-lift*p.stride,9.+step*p.stride)
    knee,ankle=two_bone_ik_spatial(hip,goal,23.,21.,(side*.65,0.,1.),fold_margin=.3,extension_margin=.3)
    a,b,d=map(Q,(hip,knee,ankle))
    segment(c,name+'_upper',a,b,21.5,14.5,'body',far)
    segment(c,name+'_lower',b,d,14.5,10.0,name+'_upper',far)
    with c.part(name+'_foot',at=d,parent=name+'_lower',key=('foot',yaw,far,side)):
        if c.cached:return
        P,_=yaw_camera(yaw,0.,depth_to_y=.075)
        c.oval(P((0,0,5)),20.0,7.8,FUR_DARK if far else FUR,INK,1.35)
        c.oval(P((0,-1.5,5)),17.2,5.0,FUR if far else FUR_LIGHT,None)
        for x in (-11,0,11):
            q=P((x,1.5,14-abs(x)*.20))
            c.oval(q,3.35,3.05,BELLY_DARK,INK,.7,angle=math.sin(math.radians(yaw))*20)
            shape(c,[(q[0]-2.8,q[1]-.7),(q[0]+2.8,q[1]-.7),(q[0]+2.0,q[1]+3.9),(q[0],q[1]+5.1),(q[0]-2.0,q[1]+3.9)],TOOTH,INK,.6)


def draw_arm(c,p,yaw,Q,side,far):
    name=('left' if side<0 else 'right')+'_arm'
    s=math.sin(math.tau*p.cycle+(0 if side<0 else math.pi))*p.stride
    sh=(side*58.,-76.,15.)
    goal=(side*(70.+19*p.gesture),-15.-32*p.gesture,42.+14*s+14*p.gesture)
    if p.dead:goal=(side*43.,-12.,10.)
    elbow,hand=two_bone_ik_spatial(sh,goal,46.,39.,(side*.75,.1,-.7),fold_margin=.4,extension_margin=.4)
    a,b,d=map(Q,(sh,elbow,hand))
    # Continuous fleshy arm contour over solved upper and lower bones;
    # avoid a dark ring across the elbow as on a mechanical joint.
    points=[(0.,0.),(b[0]-a[0],b[1]-a[1]),(d[0]-a[0],d[1]-a[1])]
    with c.part(name,at=a,parent='body'):
        radii=(26.,21.5,13.5)
        edges=[[],[]]
        for i,(x,y) in enumerate(points):
            v=points[max(0,i-1)];w=points[min(2,i+1)]
            dx,dy=w[0]-v[0],w[1]-v[1];ll=max(.1,math.hypot(dx,dy));nx,ny=-dy/ll,dx/ll
            for j,sign in enumerate((-1,1)):
                edges[j].append((x+sign*nx*radii[i],y+sign*ny*radii[i]))
        dx,dy=points[1];ll=max(.1,math.hypot(dx,dy));tx,ty=dx/ll,dy/ll
        nx,ny=-ty,tx
        cap=[(-tx*7+nx*8,-ty*7+ny*8),(-tx*10,-ty*10),(-tx*7-nx*8,-ty*7-ny*8)]
        shape(c,edges[0]+[points[-1]]+edges[1][::-1]+cap,FUR_DARK if far else FUR,INK,1.4)
        light=[(mix(x,q[0],.62),mix(y,q[1],.62)) for (x,y),q in zip(points,edges[0])]
        c.spline_line(light,FUR if far else FUR_LIGHT,2.7,steps=6)
        for i in range(2):
            x,y=points[i];xx,yy=points[i+1]
            for t in (.25,.62):
                px,py=mix(x,xx,t),mix(y,yy,t)
                c.spline_line([(px-1.2,py-1.8),(px,py),(px+1.5,py+2.4)],FUR_DARK,.8,steps=3)
    angle=math.degrees(math.atan2(d[1]-b[1],d[0]-b[0]))-90
    # Four small rounded digits on the wrist, with tiny pale tips.
    with c.part(name+'_hand',at=d,degrees=angle,parent=name,key=('hand',far,round(p.gesture*4)/4)):
        if c.cached:return
        fill=FUR_DARK if far else FUR
        c.oval((0,0),14.0,12.0,fill,INK,1.1)
        for x,l in [(-11,13),(-3.6,19),(4.5,19),(11.0,13)]:
            pts=[(x*.6,2),(x,6),(x*1.04,l)]
            c.spline_line(pts,INK,8.4,steps=4)
            c.spline_line(pts,fill,6.1,steps=4)
            shape(c,[(x*1.04-2.2,l-1.4),(x*1.04+2.2,l-1.4),(x*1.04+1.4,l+3),(x*1.04-.2,l+6),(x*1.04-1.8,l+2)],TOOTH,INK,.7)
        c.oval((-1.6,-2),4.8,4.2,FUR if far else FUR_LIGHT,None)


def draw_head(c,p,yaw,Q,back):
    pos=Q(head_center(p));co=math.cos(math.radians(yaw));si=math.sin(math.radians(yaw));s=1 if si>=0 else -1
    fr=abs(co);side=abs(si);g=round(p.gape*12)/12;blink=round(p.blink*6)/6
    scale=1-.48*p.dead
    with c.part('head',at=pos,parent='body',key=('head',yaw,g,blink,round(p.dead,3),back)):
        if c.cached:return
        def P(x,y):return (s*x,y*scale)
        def S(points,fill,edge=None,w=1.2):shape(c,[P(*q) for q in points],fill,edge,w)
        def O(x,y,rx,ry,fill,edge=None,w=1,angle=0):c.oval(P(x,y),rx,ry*scale,fill,edge,w,angle*s)
        if back:
            O(0,0,31,30,FUR_DARK,INK,1.6)
            O(-2,-2,28,26,FUR,None)
            return
        w=math.hypot(49*fr,46*side)
        mx=18*side+1.5;mw=40.-7.*side;top=-4.5;bottom=10+29*g
        # The face and jaw form a single continuous skin contour. The
        # upper eye ridge stays put while the lower jaw drops for speech.
        S([(-w,-5),(-w*.85,-19),(-w*.43,-29),(w*.18,-29),(w*.65,-23),
           (w*.95,-14),(mx+mw+3,top+6),(mx+mw+4,bottom-8),
           (mx+mw*.72,bottom+5),(mx-.05*mw,bottom+7),
           (mx-mw*.75,bottom+4),(-w*.87,13)],FACE_SHADE,INK,1.6)
        S([(-w+3,-6),(-w*.79,-18),(-w*.37,-26),(w*.19,-26),(w*.63,-21),
           (w*.92,-12),(mx+mw+1,top+7),(mx+mw+1,bottom-7),
           (mx+mw*.63,bottom+3),(mx,bottom+4),(mx-mw*.73,bottom+1),(-w*.80,11)],FACE)
        S([(-w*.71,-11),(-w*.40,-23),(w*.03,-24),(w*.41,-18),(w*.18,-10),
           (-w*.30,-3),(-w*.63,-2)],FACE_LIGHT)
        # Glossy eyes, dark beads rather than white human eyeballs.
        eyes=[(6*side-15*fr,-15+side*1.5,8.6)]
        visible=smoothstep(max(0.,min(1.,(fr-.23)/.65)))
        if visible>.075:eyes.append((6*side+15*fr,-15-side*2.4,8.1*visible))
        for x,y,r in eyes:
            O(x,y,r+2.2,r+1.8,FACE_SHADE)
            O(x,y+.65,r+1.25,r+.75,FACE_LIGHT)
            if blink>.95:
                c.spline_line([P(x-r,y),P(x,y-1.6),P(x+r,y)],INK,1.5,steps=5)
            else:
                h=r*(1-.80*blink)
                O(x,y+.5*blink,r,h,EYE,INK,.7)
                O(x+r*.19,y+h*.30,r*.38,h*.41,'#65463a')
                O(x-r*.26,y-h*.33,r*.27,h*.27,'#fff6e0')
                O(x+r*.30,y+h*.32,r*.10,h*.11,'#e6c7a7')
            # A thicker, irregular brow ridge differentiates the mature face.
            c.spline_line([P(x-r-1,y-3),P(x-r*.67,y-r-2.5),P(x+r*.18,y-r-3),P(x+r*.87,y-r*.60)],FACE_SHADE,2.2,steps=5)
        # Irregular upper and lower lips, huge dark gape, tongue and fangs.
        h=bottom-top
        rim=[(mx-mw,top+1.5),(mx-mw*.72,top-1.5),(mx-mw*.23,top+.6),
             (mx+mw*.35,top+.5),(mx+mw*.82,top-2.3),(mx+mw,top+.5),
             (mx+mw*.88,bottom-h*.42),(mx+mw*.55,bottom-1.5),(mx,bottom+1),
             (mx-mw*.56,bottom-1.5),(mx-mw*.88,bottom-h*.42)]
        S(rim,MOUTH,INK,1.1)
        if g>.19:
            S([(mx-mw*.73,top+h*.43),(mx-mw*.30,top+h*.30),(mx+mw*.34,top+h*.31),
               (mx+mw*.71,top+h*.48),(mx+mw*.60,bottom-3),(mx,bottom-1),(mx-mw*.63,bottom-3)],MOUTH_LIGHT)
            S([(mx-mw*.63,bottom-4),(mx-mw*.54,bottom-h*.32),(mx-mw*.22,bottom-h*.40),
               (mx+.8,bottom-h*.31),(mx+mw*.29,bottom-h*.40),(mx+mw*.58,bottom-h*.28),
               (mx+mw*.67,bottom-3),(mx,bottom)],TONGUE,TONGUE_DARK,.7)
            c.spline_line([P(mx+.8,bottom-h*.30),P(mx-1,bottom-h*.19),P(mx-.7,bottom-2)],TONGUE_DARK,.9,steps=4)
            if g>.43:
                c.spline_line([P(mx-mw*.43,bottom-h*.29),P(mx-mw*.28,bottom-h*.32),
                               P(mx-mw*.14,bottom-h*.26)],'#ef9891',1.05,steps=4)
        def fang(x,y,width,length,upper):
            d=1 if upper else -1
            S([(x-width*.5,y),(x+width*.5,y),(x+width*.35,y+d*length*.62),
               (x+width*.10,y+d*length*.96),(x-width*.10,y+d*length),(x-width*.32,y+d*length*.60)],TOOTH,'#ad815b',.6)
        for u,ln in [(-.81,13.0),(-.50,7.7),(-.18,6.8),(.17,6.8),(.50,7.7),(.81,13.0)]:
            fang(mx+u*mw,top+1.6-abs(u)**2*1.7,5.0 if abs(u)<.7 else 5.2,min(ln,h*.42),True)
        for u,ln in [(-.69,4.8),(-.35,5.8),(.03,4.2),(.38,5.6),(.69,4.4)]:
            fang(mx+u*mw,bottom-.8-abs(u)**2*h*.46,4.4,min(ln,h*.28),False)
        c.spline_line([P(mx-mw*.85,bottom-2),P(mx-mw*.44,bottom+3.5),P(mx+.10*mw,bottom+4.0),P(mx+mw*.79,bottom+.1)],FACE_LIGHT,1.6,steps=6)
        for x,y,r in [(-25,-3,1.15),(-26,4,.9),(-23,9,.7),(-11,-25,.75),(18,-23,1.0),(-4,-26,.7),(-27,-10,.7)]:
            O(x,y,r,r*.72,FACE_SHADE)


def view_frame(p,yaw):
    Q,depth=camera(yaw,p);back=math.cos(math.radians(yaw))<-.8
    c=PartScene(sys.modules[__name__],subpixel=True)
    far,near=sorted((-1,1),key=lambda s:depth((s*24,0,0)))
    draw_leg(c,p,yaw,Q,far,abs(yaw)>14)
    draw_leg(c,p,yaw,Q,near,False)
    if not back:draw_fan(c,p,yaw,Q,depth)
    shoulder_far=[j for j in range(CROWN_COUNT,len(FAN_ANGLES)) if abs(math.sin(math.radians(yaw)))>.35 and (FAN_ANGLES[j]<0)==(far<0)]
    shoulder_near=[j for j in range(CROWN_COUNT,len(FAN_ANGLES)) if j not in shoulder_far]
    if shoulder_far:draw_fan(c,p,yaw,Q,depth,back,shoulder_far)
    if abs(yaw)>18 and not back:draw_arm(c,p,yaw,Q,far,True)
    draw_body(c,p,yaw,Q,depth)
    if not back:
        draw_head(c,p,yaw,Q,False)
    else:
        draw_head(c,p,yaw,Q,True)
        draw_fan(c,p,yaw,Q,depth,True)
    if abs(yaw)<=18 or back:draw_arm(c,p,yaw,Q,far,False)
    draw_arm(c,p,yaw,Q,near,False)
    if shoulder_near:draw_fan(c,p,yaw,Q,depth,back,shoulder_near)
    return c.finish(ground_lock=True)


def _render_frame(row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else (
        180. if row.startswith('back_') else 0. if row.startswith('front_') else
        (88. if row.startswith('profile_') else SIDE_YAW)*(-1 if left else 1))
    return view_frame(pose(row,i,n),yaw)


TRACK_PARENTS={'head':'body'}
TRACK_PARENTS.update({f'fan_lobe_{j:02d}':('head' if j<CROWN_COUNT else 'body') for j in range(len(FAN_ANGLES))})
for side in ('left','right'):
    name=side+'_arm'
    TRACK_PARENTS.update({name:'body',name+'_hand':name})
    name=side+'_leg'
    TRACK_PARENTS.update({name+'_upper':'body',name+'_lower':name+'_upper',name+'_foot':name+'_lower'})


@great_density()
def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transforms={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transforms,track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transforms,out_dir,
        tween_rows=TWEENS,track_parents=TRACK_PARENTS,require_parts=True,
        gait_cycle_px={r:SCALE*GAIT.stride*math.sin(math.radians(SIDE_YAW))/GAIT.stance for r in ('walk','walk~mirrored')})
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
