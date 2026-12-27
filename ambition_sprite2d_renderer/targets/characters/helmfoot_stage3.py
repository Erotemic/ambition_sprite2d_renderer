"""Great Helmfoot: fortress-like steel helmet, layered armor and heavy reptilian tail, with a tall leather boot hanging on a chain.

Final-stage independent procedural character. Earlier forms are not modified.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import math
from pathlib import Path
import random
import sys

import numpy as np
from PIL import Image

from ...authoring.facing_rows import FacingRows
from ...authoring.part_flipbook import publish_rig_flipbook
from ._grotesque_great_scene import GrowthScene as PartScene, SCALE, great_density
from ...authoring.rig import frame_phase, smoothstep, smooth_track, yaw_camera, two_bone_ik_spatial
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ._grotesque_arrival import arrival_source

TARGET_NAME = 'helmfoot_stage3'
LOGICAL_SIZE = (450, 306)
LOGICAL_CX, LOGICAL_GROUND = 225.0, 288.0
FRAME_SIZE = tuple(v*5//3 for v in LOGICAL_SIZE)
CX, GROUND = LOGICAL_CX*SCALE, LOGICAL_GROUND*SCALE
BODY_BOX = tuple(round(v*SCALE) for v in (118, 104, 332, 289))
SIDE_YAW = 55.
TURN_YAWS = tuple(-SIDE_YAW + 2*SIDE_YAW*i/8 for i in range(9))
BASE_ROWS = [('idle',16,90), ('walk',16,130), ('talk',20,75),
             ('front_idle',16,90), ('front_talk',20,75), ('profile_idle',16,90),
             ('back_idle',16,90), ('turnaround',9,65), ('rattle',20,70),
             ('notice',12,65), ('hit',10,55), ('transform',20,70),
             ('death',16,65), ('death_idle',1,200)]
FACING = FacingRows.from_animations({r:{'frames':n,'duration_ms':ms}
                                     for r,n,ms in BASE_ROWS},None,alternate=True)
ROWS = FACING.rows()
MIRROR_OF = FACING.mirror_of
LOOPS = {'idle','walk','talk','front_idle','front_talk','profile_idle','back_idle','death_idle'}
TWEENS = []
GAIT = Gait(stride=37., stance=.74, lift=8., swing='smoothstep')

INK='#272522'; STEEL='#414449'; RIM='#787c79'; EDGE='#a7aaa0'; DARK='#22272b'
SKIN='#c3aa8a'; SKIN_LIGHT='#e0cdb0'; SKIN_DARK='#80745e'; CLAW='#4b453a'
TAIL='#284b55'; TAIL_LIGHT='#4c7379'; TAIL_DARK='#172e36'
WOOD='#594935'; WOOD_LIGHT='#b59b6d'
LEATHER='#a94d3a'; LEATHER_LIGHT='#cf7954'; LEATHER_DARK='#683729'
BRASS='#b68b52'; BRASS_LIGHT='#dfb975'; BRASS_DARK='#6b5033'

ACTOR_METADATA = {
    'actor':{'character_id':TARGET_NAME,'display_name':'Helmfoot (Stage III)'},
    'body':{'body_plan':'Biped','body_kind':'Large','mass_class':'Heavy',
            'traits':['grotesque','magical','stage_3','armored_body','tail'], 'locomotion_hint':'Walk'},
    'capabilities':{'traversal':{'walk':True,'door_access':['public']},
                    'interactions':{'talk':True,'open_doors':['public']}},
    'brain':{'default_preset':'patrol_peaceful'},'actions':{'default_preset':'peaceful'},
    'visual':{'default_pose':'idle','portrait':{'animation':'front_idle','frame':0,
        'face_guide':{'center':{'x':CX,'y':GROUND-100.*SCALE},'size':{'w':130.*SCALE,'h':132.*SCALE},
                      'source_size':{'w':FRAME_SIZE[0],'h':FRAME_SIZE[1]}}}},
    'tags':['magical','grotesque'],
    'authoring_description':'Great Helmfoot: fortress-like steel helmet, layered armor and heavy reptilian tail, with a tall leather boot hanging on a chain.',
    'animation_bindings':{key:{'animation':row,'events':[]} for key,row in {
        'default':'idle','locomotion.walk':'walk','locomotion.turnaround':'turnaround',
        'interaction.talk':'talk','combat.hurt':'hit','combat.death':'death'}.items()},
}

@dataclass(frozen=True)
class Pose:
    cycle:float=0.
    stride:float=0.
    bob:float=0.
    gape:float=.24
    alert:float=0.
    shake:float=0.
    dead:float=0.

SPEECH=[(0,.24),(.10,.65),(.19,.15),(.29,.88),(.40,.25),(.50,.06),
        (.60,.76),(.70,.94),(.81,.19),(.91,.60),(1,.24)]

def pose(row,i,n):
    if row=='transform':row,i,n=arrival_source(i,n,'rattle',20,10)
    t=frame_phase(i,n,row in LOOPS);a=math.tau*t
    if row in ('idle','front_idle','profile_idle','back_idle'):
        return Pose(t,bob=.5*math.sin(a),gape=.24+.03*math.sin(a))
    if row=='walk':
        # Two gentle weight shifts per cycle, without a cusp or a rapid
        # head/hip shake on every passing step.
        return Pose(t,1.,-.85*(1.-math.cos(2*a)),.25)
    if row in ('talk','front_talk'):
        g=smooth_track(t,SPEECH)
        return Pose(t,bob=-.6*g,gape=g,shake=.09)
    if row=='turnaround':return Pose()
    if row=='rattle':
        k=math.sin(math.pi*t)**2
        return Pose(t,bob=-2*k,gape=.24+.55*k,alert=k,shake=k)
    if row=='notice':
        k=math.sin(math.pi*t);return Pose(t,bob=-2*k,gape=.24+.48*k,alert=k,shake=.5*k)
    if row=='hit':
        k=math.sin(math.pi*t);return Pose(t,bob=3*k,gape=.24+.25*k,alert=-k,shake=k)
    if row in ('death','death_idle'):
        k=1. if row=='death_idle' else smoothstep(t)
        return Pose(k if row=='death_idle' else t,gape=.24*(1-k),dead=k)
    raise ValueError(row)


def shape(c,pts,fill,edge=INK,w=1.2):c.spline_polygon(pts,fill,edge,w,steps=6)
def stroke(c,pts,fill,w=1.2):c.spline_line(pts,fill,w,steps=6)
def mix(a,b,t):return a+(b-a)*t

def camera(yaw,p, floor_offset=0.):
    P,depth=yaw_camera(yaw,LOGICAL_CX,depth_to_y=.13)
    tilt=math.radians(3.2*p.shake*math.sin(math.tau*p.cycle*3))
    def Q(q):
        x,y,z=q
        # The crouch lowers the body, rather than stretching its legs.
        y=y*(1-.40*p.dead)
        # Confine the rocking motion to the upper body, with a smooth
        # transition instead of twisting the hip but not the knee.
        angle=tilt*smoothstep(max(0.,min(1.,(-y-40.)/45.)))
        x,z=x*math.cos(angle)-z*math.sin(angle),x*math.sin(angle)+z*math.cos(angle)
        return P((x,LOGICAL_GROUND+y+p.bob+floor_offset,z))
    return Q,depth


def loc(Q,at):
    def L(q):
        x,y=Q(q);return x-at[0],y-at[1]
    return L


def steel(c,pts,center,radii,*,tone=1.,bright=.95,outline=1.35):
    """Shade a curved sheet of dark iron with soft, directional glints.

    The mask comes from its own outline; the shading is continuous
    across the panel. This is local-raster artwork in the part scene.
    """
    shape(c,pts,STEEL,None)
    im=c.local.image;box=im.getbbox()
    if box:
        x=(np.arange(box[0],box[2])+.5)/c.s-c.center[0]
        y=(np.arange(box[1],box[3])+.5)/c.s-c.center[1]
        u=(x[None,:]-center[0])/radii[0];v=(y[:,None]-center[1])/radii[1]
        sphere=np.sqrt(np.maximum(0,1.-u*u-v*v))
        light=(.19+.42*sphere-.075*u-.045*v
               +bright*.32*np.exp(-((u+.38+.20*v)/.34)**2-((v+.34)/.85)**2)
               +.085*np.exp(-((u-.68)/.17)**2-((v-.12)/1.0)**2))*tone
        arr=np.asarray(im.crop(box)).copy()
        arr[:,:,:3]=np.clip(light[:,:,None]*np.array([116.,122.,125.])+np.array([8.,8.,7.]),0,255).astype(np.uint8)
        im.paste(Image.fromarray(arr),box[:2])
    stroke(c,pts+[pts[0]],INK,outline)


def rivet(c,x,y,r=2.):
    c.disk((x,y),r,'#55595a',INK,.7)
    c.disk((x-.45,y-.45),max(.5,r*.44),'#acafa8',None)


def tail(c,p,yaw,Q):
    at=Q((0,-34,-17));L=loc(Q,at);a=math.tau*p.cycle
    # A flexible tapered reptile tail, originating behind the waist.
    wag=(.7+4.4*p.stride+2.4*p.shake)*math.sin(a-.8)*(1-p.dead)
    key=('tail',yaw,round(wag*2)/2,round(p.dead,3))
    wag=round(wag*2)/2
    with c.part('tail',at=at,parent='body',key=key):
        if c.cached:return
        def curve(t):
            return (-24*t+wag*t*t+18*t**3,-34+20*math.sin(t*math.pi/2)-25*t**5,-17-140*t+20*t**8)
        def P(t,u):
            x,y,z=curve(t);r=25.5*(1-t)**.72+.25
            return L((x+u*r,y-u*r*.13,z))
        # The thickness has a vertical component even when seen in profile.
        def edge(t,s):
            x,y,z=curve(t);r=25.5*(1-t)**.72+.25
            return L((x+s*r*.68,y-s*r*.72,z))
        ts=[i/16 for i in range(17)]
        contour=[edge(t,-1) for t in ts]+[edge(t,1) for t in ts[::-1]]
        shape(c,contour,TAIL,INK,1.05)
        stroke(c,[P(t,0) for t in ts],TAIL_LIGHT,1.7)
        for j in range(1,18):
            t=j/19
            x,y=edge(t,-.7);xx,yy=P(t+.036,0);xxx,yyy=edge(t,.65)
            stroke(c,[(x,y),(xx,yy),(xxx,yyy)],TAIL_DARK,.68)
            if j%2==0:c.oval((xx-.5,yy-.5),.8,.5,'#83a0a1',None)


def leg_joints(p,yaw,side):
    step,lift=GAIT.foot_offset(p.cycle,0. if side<0 else .5)
    step*=p.stride;lift*=p.stride
    hip=(side*44.,-45.,-9.)
    # Keep planted ankles on their own projected floor line. The body's
    # bob and the visual depth offset of forward travel must not move a
    # supporting foot up and down. The IK knee absorbs the weight shift.
    compensation=0. if p.dead else p.bob+.13*math.cos(math.radians(yaw))*step
    goal=(side*(47.+8*p.dead),-5.-lift-compensation,8.+step)
    knee,ankle=two_bone_ik_spatial(hip,goal,36.,32.,(side*.60,0.,1.3),fold_margin=.5,extension_margin=.5)
    return hip,knee,ankle


def leg(c,p,yaw,Q,side,far):
    name=('left' if side<0 else 'right')+'_leg'
    hip,knee,ankle=leg_joints(p,yaw,side)
    a,b,d=map(Q,(hip,knee,ankle))
    pts=[(0.,0.),(b[0]-a[0],b[1]-a[1]),(d[0]-a[0],d[1]-a[1])]
    with c.part(name,at=a,parent='body'):
        lr=[];rr=[]
        for i,((x,y),r) in enumerate(zip(pts,(23.,18.0,9.8))):
            q=pts[max(0,i-1)];v=pts[min(2,i+1)];dx,dy=v[0]-q[0],v[1]-q[1]
            n=max(.1,math.hypot(dx,dy));nx,ny=-dy/n,dx/n
            lr.append((x+nx*r,y+ny*r));rr.append((x-nx*r,y-ny*r))
        shape(c,lr+[pts[-1]]+rr[::-1]+[(0,-9)],SKIN_DARK if far else SKIN,INK,1.3)
        stroke(c,[(mix(x,q[0],.49),mix(y,q[1],.49)) for (x,y),q in zip(pts,rr)],SKIN if far else '#d5bea0',5.2)
        stroke(c,[(mix(x,q[0],.44),mix(y,q[1],.44)) for (x,y),q in zip(pts,rr)],SKIN if far else SKIN_LIGHT,1.9)
        for j in (1,2):
            x,y=pts[j];q=pts[j-1];dx=x-q[0];dy=y-q[1];n=max(1,math.hypot(dx,dy));nx,ny=-dy/n,dx/n
            for k in (1.,3.8):
                px=x-dx/n*k;py=y-dy/n*k
                stroke(c,[(px+nx*2.8,py+ny*2.8),(px,py+1),(px-nx*2.0,py-ny*2.0)],'#8f7d64' if not far else '#625747',.67)
    # Dark, splayed animal toes and short black claws.
    with c.part(name+'_foot',at=d,parent=name,key=('foot',yaw,far)):
        if not c.cached:
            P,_=yaw_camera(yaw,0.,depth_to_y=.13)
            c.oval(P((0,-.5,4)),16.6,7.2,SKIN_DARK if far else '#8f7e65',INK,1.1)
            toes=sorted([-11.,0.,11.],key=lambda x:-x*math.sin(math.radians(yaw)))
            for x in toes:
                q=P((x,0.,7.));v=P((x*1.40,2.,21.-abs(x)*.30));tip=P((x*1.65,3.2,28.-abs(x)*.4))
                stroke(c,[q,v,tip],INK,7.8);stroke(c,[q,v],SKIN_DARK if far else '#9d8a6d',5.5)
                shape(c,[v,(tip[0],tip[1]-1.4),tip,(tip[0]-.7,tip[1]+.8)],CLAW,INK,.62)
    # Rounded metal hip socket; separate from the knee, like the Bosch form.
    with c.part(name+'_socket',at=a,parent='body',key=('socket',yaw,far,side)):
        if c.cached:return
        si=abs(math.sin(math.radians(yaw)));w=16.+12.*si
        q=[(-w,-6),(-w*.5,-14),(w*.40,-14),(w,-7),(w*.98,3),(w*.55,10),(0,13),(-w*.73,7)]
        steel(c,q,(0,-3),(w+2,17),tone=.90 if far else 1.)
        stroke(c,[(-w*.84,-4),(-w*.43,-11),(w*.30,-11),(w*.72,-6)],RIM,.85)
        rivet(c,0,-8,1.7)


def body(c,p,yaw,Q):
    at=Q((0,-45,-4));s=math.sin(math.radians(yaw));co=math.cos(math.radians(yaw))
    with c.part('body',at=at,key=('body',yaw,round(p.dead,3))):
        if c.cached:return
        k=1-.40*p.dead;w=math.hypot(54*co,52*s)
        pts=[(-w,-10),(-w*.72,-24),(-w*.05,-28),(w*.75,-23),(w,-10),(w*.88,6),(w*.49,20),(0,24),(-w*.68,15),(-w,3)]
        pts=[(x,y*k) for x,y in pts]
        steel(c,pts,(0,-2*k),(w+3,28*k),tone=.79)
        stroke(c,[(-w*.62,-9*k),(-w*.40,4*k),(-w*.08,15*k),(w*.28,17*k)],'#818681',1.0)
        for j in range(3):
            x=-w*.48+j*w*.46;rivet(c,x,7*k-abs(x)*.09,1.35)
        stroke(c,[(-w*.7,-18*k),(0,-20*k),(w*.65,-15*k)],'#545a59',.8)


def helmet(c,p,yaw,Q):
    at=Q((0,-105,12));co=math.cos(math.radians(yaw));si=math.sin(math.radians(yaw))
    side=abs(si);fr=max(0.,co);back=co<-.35;s=1 if si>=0 else -1
    k=1-.40*p.dead;g=round(p.gape*16)/16
    # Continuous front-to-side geometry. The overhanging brow, mouth
    # opening and lower steel scoop share the same orientation.
    w=math.hypot(50*co,64*si)
    def P(x,y):return s*x*1.27,y*k*1.19
    def points(q):return [P(*v) for v in q]
    def S(q,col,edge=INK,sw=1.2):shape(c,points(q),col,edge,sw)
    def V(q,col,sw=1.2):stroke(c,points(q),col,sw)
    def O(x,y,rx,ry,col,edge=None,sw=1.,angle=0):c.oval(P(x,y),rx*1.20,ry*k*1.15,col,edge,sw,angle*s)
    with c.part('helmet',at=at,parent='body',key=('helmet',yaw,round(p.dead,3))):
        if not c.cached:
            dome=[(-w,-1),(-w*.99,-19),(-w*.83,-39),(-w*.46,-56),
                  (-w*.10,-68),(w*.39,-54),(w*.82,-37),(w*.99,-13),
                  (w*.94,6),(w*.64,23),(w*.12,30),(-w*.52,23),(-w*.91,12)]
            steel(c,points(dome),P(-w*.14,-13),((w+3)*1.27,51*k),tone=1.10)
            # Crown seam and scattered, deliberately small rivets.
            V([(-w*.82,-29),(-w*.46,-42),(-w*.05,-46)],'#777b78',1.4)
            # Reinforced brow and raised crown band: a forged ridge is
            # integral to the larger shell, not a different helmet.
            S([(-w*.77,-30),(-w*.53,-51),(-w*.16,-63),(w*.10,-59),(w*.48,-44),(w*.78,-28),(w*.63,-25),(w*.29,-34),(-w*.09,-51),(-w*.40,-44),(-w*.68,-25)],'#4b5052',INK,1.0)
            V([(-w*.71,-30),(-w*.43,-49),(-w*.11,-59),(w*.26,-47),(w*.65,-28)],BRASS,2.1)
            for u in (-.48,-.17,.20,.51):rivet(c,*P(w*u,-44+abs(u)*24),1.8)
            V([(-w*.92,-7),(-w*.95,5),(-w*.74,17)],'#202527',1.1)
            for x,y in [(-w*.67,-28),(-w*.4,-37),(w*.02,-39),(w*.54,-31)]:
                if back or x<w*.04 or fr>.8:rivet(c,*P(x,y),1.35)
            rng=random.Random(923)
            for _ in range(9):
                x=rng.uniform(-w*.62,w*.58);y=rng.uniform(-35,5)
                V([(x,y),(x+.75,y-1.7)],'#666b69',.42)
    if back:
        with c.part('back_seam',at=at,parent='helmet',key=('back',yaw,round(p.dead,3))):
            if c.cached:return
            V([(-5,-43),(-7,-20),(-3,2),(0,25)],'#1c2123',1.35)
            V([(-3,-42),(-5,-20),(-1,2),(2,23)],'#7b7c76',.7)
            for x in (-11,8):
                for y in (-24,-5,12):rivet(c,*P(x,y),1.5)
        return
    # The black opening is a sloped crescent, narrow at the rear hinge.
    hinge_x=-11.*side;mx=30.*side;mw=37.-6.*side
    lip_y=12.+9*g
    with c.part('aperture',at=at,parent='helmet',key=('aperture',yaw,g,round(p.dead,3))):
        if not c.cached:
            aperture=[(mx-mw,-18),(mx-mw*.54,-24),(mx+mw*.04,-20),
                      (mx+mw*.57,-12),(mx+mw,-1),(mx+mw*.91,lip_y-2),
                      (mx+mw*.35,lip_y+4),(mx-mw*.32,lip_y+3),(hinge_x-3,2)]
            if fr>.0:
                front_ap=[(-37,-6),(-32,-19),(-15,-23),(15,-23),(32,-19),
                          (37,-6),(30,lip_y-1),(0,lip_y+3),(-30,lip_y-1)]
                f=fr**4
                aperture=[(mix(x,a,f),mix(y,b,f)) for (x,y),(a,b) in zip(aperture,front_ap)]
            S(aperture,'#151718','#202222',1.05)
            # Slots curve over the open brow. A tiny warm glimmer, not
            # a cartoon eyeball, gives the darkness some expression.
            f=fr**4
            brow=[(mx-mw*.86,-17),(mx-mw*.34,-20),(mx+mw*.27,-16),(mx+mw*.77,-5)]
            front_brow=[(-33,-14),(-13,-21),(13,-21),(33,-14)]
            V([(mix(x,a,f),mix(y,b,f)) for (x,y),(a,b) in zip(brow,front_brow)],'#91938a',1.0)
            for i,u in enumerate((-.86,-.65,-.43,-.22,0.,.22,.43,.65,.86)):
                x=mix(mx+mw*u,40*u,fr**4);y=mix(-18+10*(u+.15)**2,-20+6*u*u,fr**4)
                bottom=lip_y-1+2*math.cos(u*2.)
                V([(x,y),(x+5*side*u, mix(y,bottom,.52)),(x+6*side,bottom)],'#4e5557',3.4)
                V([(x-.45,y+.5),(x+5*side*u-.45,mix(y,bottom,.52)),(x+6*side-.45,bottom-1)],'#a0a39a',.72)
            if g>.48:O(mx+4*side,-2,2.2,1.05,'#cbb68c',None)
    # The lower half is a broad, pivoting bowl with rolled steel lip.
    # The front edge descends with speech but stays pinned to its hinges.
    with c.part('visor',at=at,parent='helmet',key=('visor',yaw,g,round(p.dead,3))):
        if not c.cached:
            h=13.5+11*g;front=w*.91+29*side
            bowl=[(hinge_x-24*fr-17*side,-5),(hinge_x+1,-6),
                  (mx+mw*.45,h-3),(front,h-35*side),
                  (front-6,h+15),(mx+mw*.53,31+3*g),
                  (mx-mw*.20,36+4*g),(hinge_x-20*fr-12*side,23),
                  (hinge_x-24*fr-17*side,10)]
            f=fr**4
            front_bowl=[(-44,-4),(-26,4),(0,h+2),(44,-4),
                        (42,h+10),(25,35+3*g),(0,40+4*g),(-30,30),(-43,12)]
            bowl=[(mix(x,a,f),mix(y,b,f)) for (x,y),(a,b) in zip(bowl,front_bowl)]
            steel(c,points(bowl),P(mx,17),(max(36.,mw+21)*1.27,32*k),tone=1.30,bright=1.35)
            V([bowl[0],bowl[1],bowl[2],bowl[3]],BRASS_DARK,4.2)
            V([bowl[0],bowl[1],bowl[2],bowl[3]],BRASS_LIGHT,2.4)
            # A second rolled guard and brass rivets reinforce the massive jaw.
            V([(x*.91,y+5) for x,y in bowl[:4]],'#25292b',3.8)
            V([(x*.91,y+5) for x,y in bowl[:4]],BRASS,1.25)
            # Rolled, riveted reinforcement strip along the lower jaw.
            V([bowl[8],bowl[7],bowl[6],bowl[5],bowl[4]],'#252a2c',4.6)
            V([bowl[8],bowl[7],bowl[6],bowl[5],bowl[4]],BRASS,2.3)
            for bx,by in (bowl[7],bowl[6],bowl[5]):rivet(c,*P(bx*.96,by-3),1.6)
            V([(hinge_x-11*fr-7*side,20),(mx-mw*.13,29+4*g),(mx+mw*.34,29+3*g)],'#33383a',1.0)
            # Tarnish and hammered scratches follow the curved bowl.
            for x,y in [(mx+9,18),(mx+5,20),(mx-14,16),(mx+18,15)]:
                V([(x,y),(x+1.6,y-2.6)],'#878982',.6)
    # Hinge rivet on the near side (two visible on the front). The disk
    # stays on the helmet instead of drifting with the visor's lower lip.
    with c.part('hinges',at=at,parent='helmet',key=('hinges',yaw,round(p.dead,3))):
        if c.cached:return
        hinges=[(-w*.48,-2,14.0)] if side>.65 else [(-w*.73,-2,12.0),(w*.73,-2,12.0)]
        for x,y,r in hinges:
            O(x,y,r,r*1.14,'#5f6566',INK,1.4)
            O(x-.8,y-1.0,r*.79,r*.9,'#727776',BRASS,1.35)
            V([(x-r*.69,y-2),(x-r*.41,y-r*.66),(x+.5,y-r*.77)],'#b4b7ac',1.0)
            O(x,y,3.2,3.4,'#383c3e',INK,.75)
            O(x-.6,y-.7,1.55,1.8,'#b6b8ad',None)


def crest(c,p,yaw,Q):
    at=Q((-5,-177,-13));L=loc(Q,at);a=math.tau*p.cycle
    sway=round((.4*math.sin(a)+p.stride*2.0*math.sin(a-.8)+p.shake*2.0*math.sin(3*a-.6))*2)/2
    wire=[(-5,-177,-13),(-12,-195,-23),(-29+sway*.35,-212,-36),(-49+sway*.6,-218,-50),
          (-64+sway,-211,-62),(-71+sway,-203,-73),(-68+sway,-196,-82)]
    root=wire[-1]
    with c.part('crest',at=at,parent='helmet',key=('crest',yaw,sway,round(p.dead,3))):
        if not c.cached:
            q=list(map(L,wire));stroke(c,q,INK,6.5);stroke(c,q,WOOD,4.8)
            stroke(c,[(x-.6,y-.9) for x,y in q],WOOD_LIGHT,1.4)
            for j in (1,2,3,4):
                x,y,z=wire[j];tip=(x+(-1)**j*6,y-9-2*(j%2),z-6.)
                shape(c,[L((x-1,y,z)),L(tip),L((x+3,y+2,z))],BRASS_DARK,INK,.8)
    at=Q(root)
    angle=math.degrees(.05*math.sin(a-.7)+.20*p.stride*math.sin(a-1.1)+.26*p.shake*math.sin(3*a-1.2))
    angle*=math.sin(math.radians(yaw))*.65+.35
    # Entire hanging assembly shares the same pendular coordinate frame.
    # Six alternating forged links lead to a leather ankle loop and tall boot.
    with c.part('boot_chain',at=at,parent='crest',degrees=angle,key=('boot_chain',yaw)):
        if not c.cached:
            for j in range(6):
                cy=2.6+j*4.5;w=2.4 if j%2==0 else 1.3
                c.oval((0,cy),w,3.2,None,INK,2.1)
                c.oval((0,cy),w,3.2,None,BRASS,1.15)
                c.spline_line([(-w,cy+.5),(-w*.75,cy-1.8),(0,cy-2.8)],BRASS_LIGHT,.75,steps=4)
    theta=math.radians(angle);end=(at[0]-math.sin(theta)*28.,at[1]+math.cos(theta)*28.)
    with c.part('foot_charm',at=end,parent='boot_chain',degrees=angle,key=('tall_boot',yaw)):
        if c.cached:return
        f=math.sin(math.radians(yaw));b=abs(f);sign=1 if f>=0 else -1
        def B(front,profile):return [(mix(x,sign*u,b),mix(y,v,b)) for (x,y),(u,v) in zip(front,profile)]
        def S(front,profile,col,edge=INK,w=1.):shape(c,B(front,profile),col,edge,w)
        def V(front,profile,col,w=1.):stroke(c,B(front,profile),col,w)
        c.oval((0,2.2),3.5,4.5,BRASS,INK,.8)
        front=[(-9,6),(9,6),(8.4,15),(6.6,29),(6.6,43),(10,52),(10,58),(7,62),(-7,62),(-10,58),(-9.8,52),(-6.6,43),(-6.5,29),(-8.6,15)]
        side=[(-10,6),(10,6),(9,15),(7,29),(7,43),(9,49),(10,57),(5,62),(-17,62),(-27,58),(-29,52),(-22,46),(-10,40),(-9,15)]
        S(front,side,LEATHER)
        V([(-7,9),(-6,25),(-5,44),(-7,52)],[(-8,9),(-7,25),(-8,40),(-20,49)],LEATHER_LIGHT,2.4)
        S([(-10,6),(10,6),(10,12),(8,15),(-8,15),(-10,12)],[(-11,6),(11,6),(10,12),(8,15),(-9,15),(-10,12)],LEATHER_DARK)
        c.oval((0,6),9.5,3.0,LEATHER_DARK,INK,1.0)
        V([(-8,10),(0,11),(8,10)],[(-9,10),(0,11),(9,10)],BRASS_LIGHT,1.3)
        S([(-10,54),(-6,56),(5,56),(10,54),(10,58),(7,62),(-7,62),(-10,58)],
          [(-29,54),(-18,57),(2,57),(10,54),(10,58),(5,62),(-17,62),(-28,58)],LEATHER_DARK)
        V([(-8,58),(0,60),(8,58)],[(-26,58),(-9,60),(8,58)],BRASS,1.4)
        # Tall shaft with two distinct buckle straps and decorative seams.
        for y in (21.,36.):
            V([(-7.7,y),(0,y+1),(7.7,y)],[(-8,y),(0,y+1),(8,y)],LEATHER_DARK,5.2)
            V([(-7.7,y-1),(0,y),(7.7,y-1)],[(-8,y-1),(0,y),(8,y-1)],LEATHER_LIGHT,1.1)
            x=mix(0,sign*3.2,b)
            c.poly([(x-3.8,y-4),(x+3.8,y-4),(x+3.8,y+4),(x-3.8,y+4)],BRASS,INK,.8)
            c.poly([(x-2.1,y-2.2),(x+2.1,y-2.2),(x+2.1,y+2.2),(x-2.1,y+2.2)],LEATHER_DARK,None)
            c.line([(x-2,y),(x+3.1,y)],BRASS_LIGHT,1.)
        for k in range(4):
            yy=45+k*2
            V([(-3.0,yy),(-1.4,yy+.5)],[(-13-k*2,yy),(-11-k*2,yy+.5)],BRASS_LIGHT,.9)

@lru_cache(maxsize=32)
def rest_floor_offset(yaw):
    """One fixed grounding offset per facing, not per animation frame.

    Measure the neutral feet using the same authored toe geometry. In a
    walk, whichever foot happens to be lowest must not shift the whole
    character. This uses the scene's own supersampled bounds.
    """
    p=Pose();Q,depth=camera(yaw,p)
    c=PartScene(sys.modules[__name__],subpixel=True)
    far,near=sorted((-1,1),key=lambda side:depth((side*23,0,0)))
    straight=abs(math.sin(math.radians(yaw)))<.15
    leg(c,p,yaw,Q,far,not straight)
    leg(c,p,yaw,Q,near,False)
    _,bottom=c.visible_y_bounds()
    return LOGICAL_GROUND+.75-(bottom+1)/c.s


def dorsal_armor(c,p,yaw,Q,depth):
    # Overlapping steel plates cover the organic shoulder and tail root.
    # Geometry is bilateral and projects through the same spatial camera.
    for j,(y,z,r) in enumerate(((-66,-29,54),(-50,-58,47),(-37,-86,39),(-27,-111,27),(-23,-132,17))):
        root=(0,y,z);at=Q(root);L=loc(Q,at)
        for side in sorted((-1,1),key=lambda t:depth((t*r,0,z))):
            # When viewed from the side, the near and far plates overlap
            # as two shells, not an extra floating fin.
            pts=[L((side*x, y+dy, z+dz)) for x,dy,dz in
                 [(2,-12,9),(r*.58,-16,6),(r,-5,0),(r*.93,7,-10),
                  (r*.45,12,-16),(2,8,-17),(0,-2,-9)]]
            with c.part(f'armor_{j}_{side}',at=at,parent='body'):
                steel(c,pts,(0,0),(r+6,23),tone=1.0+.09*(j==0),bright=1.05,outline=1.2)
                stroke(c,[pts[0],pts[1],pts[2]],BRASS,1.7)
                x,y0=pts[1];rivet(c,x*.78,y0+3,1.7)
                x,y0=pts[3];rivet(c,x*.86,y0-2,1.35)
                # Short overlapping scute points rooted on each plate.
                ridge=[L((side*r*.50,y-12,z+3)),L((side*r*.68,y-42+j*4,z-4)),L((side*r*.82,y-6,z-10))]
                shape(c,ridge,STEEL,INK,1.1);stroke(c,ridge[:2],EDGE,1.)


def draw_pauldron(c,p,yaw,Q,depth):
    for side in sorted((-1,1),key=lambda side:depth((side*43.,0.,-4.))):
        root=(side*43.,-62.,-4.);at=Q(root);L=loc(Q,at)
        q=[L((side*x,y,z)) for x,y,z in [(21,-79,9),(39,-87,6),(61,-75,3),(66,-59,1),(60,-44,-7),(43,-40,-13),(26,-49,-9)]]
        with c.part(f'pauldron_{side}',at=at,parent='body'):
            steel(c,q,(0,-3),(30,30),tone=1.10,bright=1.18)
            stroke(c,q[:4],BRASS_LIGHT,2.4)
            stroke(c,q[3:]+[q[0]],BRASS,1.55)
            for i in (1,2,4):
                x,y=q[i];rivet(c,x*.77,y*.80,2.0)


def helm_crown(c,p,yaw,Q,depth):
    # Swept steel crests with broad roots on the helmet shell.
    for side in sorted((-1,1),key=lambda s:depth((s*31.,0.,-22.))):
        root=(side*30.,-151.,-18.);at=Q(root);L=loc(Q,at)
        def P(x,y,z):return L((side*x,y,z))
        q=[P(12,-151,2),P(37,-148,-2),P(45,-159,-17),P(49,-178,-31),
           P(45,-195,-47),P(29,-183,-39),P(13,-173,-28),P(9,-159,-16)]
        with c.part(f'helm_crown_{side}',at=at,parent='helmet'):
            steel(c,q,(0,-8),(45,39),tone=1.15,bright=1.18)
            stroke(c,q[1:5],BRASS_LIGHT,1.9)
            stroke(c,[q[4],q[5],q[6]],BRASS,1.2)
            r=P(33,-155,-6);rivet(c,*r,2.4)
            r=P(18,-158,-12);rivet(c,*r,1.8)
    at=Q((0,-177,-3));L=loc(Q,at)
    with c.part('helm_keel',at=at,parent='helmet'):
        q=[L(v) for v in ((-4,-167,33),(-4,-186,15),(-5,-201,-11),(-4,-190,-33),
                           (4,-172,-43),(5,-171,-13),(4,-166,19))]
        shape(c,q,STEEL,INK,1.35);stroke(c,q[:4],BRASS_LIGHT,1.8)


def view_frame(p,yaw):
    Q,depth=camera(yaw,p,0. if p.dead else rest_floor_offset(yaw));c=PartScene(sys.modules[__name__],subpixel=True)
    far,near=sorted((-1,1),key=lambda s:depth((s*23,0,0)))
    rear=math.cos(math.radians(yaw))<-.35
    if not rear:tail(c,p,yaw,Q)
    straight=abs(math.sin(math.radians(yaw)))<.15
    if not straight:leg(c,p,yaw,Q,far,True)
    body(c,p,yaw,Q)
    dorsal_armor(c,p,yaw,Q,depth)
    if straight:leg(c,p,yaw,Q,far,False)
    leg(c,p,yaw,Q,near,False)
    if rear:tail(c,p,yaw,Q)
    draw_pauldron(c,p,yaw,Q,depth)
    helmet(c,p,yaw,Q)
    helm_crown(c,p,yaw,Q,depth)
    crest(c,p,yaw,Q)
    return c.finish(ground_lock=bool(p.dead))


def _render_frame(row,i,n):
    left=row in MIRROR_OF;row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else (
        180. if row.startswith('back_') else 0. if row.startswith('front_') else
        (88. if row.startswith('profile_') else SIDE_YAW)*(-1 if left else 1))
    return view_frame(pose(row,i,n),yaw)


TRACK_PARENTS={'pauldron_-1':'body','pauldron_1':'body','tail':'body','helmet':'body','aperture':'helmet','visor':'helmet',
               'hinges':'helmet','back_seam':'helmet','crest':'helmet','boot_chain':'crest','foot_charm':'boot_chain'}
for j in range(5):
    for side in (-1,1):TRACK_PARENTS[f'armor_{j}_{side}']='body'
for side in (-1,1):TRACK_PARENTS[f'helm_crown_{side}']='helmet'
TRACK_PARENTS['helm_keel']='helmet'
for side in ('left','right'):
    name=side+'_leg'
    TRACK_PARENTS.update({name:'body',name+'_foot':name,name+'_socket':'body'})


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
