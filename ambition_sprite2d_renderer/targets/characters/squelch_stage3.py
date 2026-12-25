"""Void Squelch: a quadrupedal third-stage metamorphosis.

Independent procedural character target. The lateral eyes and puckered maw
remain recognizable; the collar becomes a luminous scalloped membrane.
The void body is black with achromatic contours, not a rescaled Stage II.
Behavior and the transformation's cause are intentionally left to the game.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys
from PIL import Image, ImageFilter

from ._grotesque_great_scene import great_density
from ...authoring import rigdoc
from ...authoring.facing_rows import FacingRows
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene as BaseScene
from ...authoring.rig import frame_phase, smoothstep, smooth_track, yaw_camera, lerp_tuple
from ...authoring.skeleton import two_bone_ik_spatial
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ...core.curves import catmull_rom_path
from ._primate_family import curve, line, tint
from ._grotesque_arrival import arrival_source

TARGET_NAME = 'squelch_stage3'
SCALE = 5 / 3
LOGICAL_SIZE = (450, 330)
LOGICAL_CX, LOGICAL_GROUND = 225., 310.
FRAME_SIZE = tuple(v * 5 // 3 for v in LOGICAL_SIZE)
CX, GROUND = LOGICAL_CX * SCALE, LOGICAL_GROUND * SCALE
BODY_BOX = tuple(round(v*SCALE) for v in (94, 133, 356, 311))
SIDE_YAW = 57.
TURN_YAWS = tuple(-SIDE_YAW + 2*SIDE_YAW*i/8 for i in range(9))
BASE_ROWS = [('idle',12,120),('walk',16,120),('talk',16,90),
             ('front_idle',12,120),('front_talk',16,90),('profile_idle',12,120),
             ('back_idle',12,120),('turnaround',9,75),('unfurl',20,90),
             ('notice',10,75),('windup',14,35),('attack_side',30,35),
             ('hit',8,65),('transform',20,70),
             ('death',18,80),('death_idle',4,160)]
FACING = FacingRows.from_animations({r:{'frames':n,'duration_ms':ms} for r,n,ms in BASE_ROWS},None,alternate=True)
ROWS = FACING.rows()
MIRROR_OF = FACING.mirror_of
LOOPS = {'idle','walk','talk','front_idle','front_talk','profile_idle','back_idle','death_idle'}
# Faces, ruff and aura use frame-dependent raster shapes. Keep their
# authored frame timing rather than interpolating unrelated raster shapes.
TWEENS = []
GAIT = Gait(stride=42.,stance=.74,lift=12.,swing='smoothstep')
BLACK='#030303'; DEEP='#0a0a0a'; DARK='#171717'; MID='#303030'
EDGE='#c4c4c4'; WHITE='#ffffff'; LIGHT='#707070'

class PartScene(BaseScene):
    s = 5
    local_size = (328, 256)
    center = (164, 124)

    def _render(self, ground_lock, *, raster_input):
        size=tuple(v*3 for v in self.module.FRAME_SIZE)
        frame=rigdoc.raster_input_canvas(size) if raster_input else Image.new('RGBA',size)
        if not self.ops:
            rigdoc.composite_canvas(frame,Image.new('RGBA',(1,1)))
        for draw in self.ops:
            binding={'part_parent':draw.parent} if draw.bound else {}
            rigdoc.blit_rotated(frame,draw.image,draw.pivot,draw.at,draw.degrees,
                part_name=draw.name,scale_y=draw.scale_y,resample_local=draw.resample_local,**binding)
        return rigdoc.downsampled_canvas(frame,self.module.FRAME_SIZE,Image.Resampling.LANCZOS)

ACTOR_METADATA = {
    'actor':{'character_id':TARGET_NAME,'display_name':'Void Squelch'},
    'body':{'body_plan':'Quadruped','body_kind':'Large','mass_class':'Heavy',
            'traits':['magical','grotesque','squelch_family','stage_3','void'], 'locomotion_hint':'Walk'},
    'capabilities':{'traversal':{'walk':True,'door_access':['public']},'interactions':{'talk':True,'open_doors':['public']}},
    'brain':{'default_preset':'patrol_peaceful'},'actions':{'default_preset':'peaceful'},
    'visual':{'default_pose':'idle','portrait':{'animation':'front_idle','frame':0,
        'face_guide':{'center':{'x':CX,'y':(LOGICAL_GROUND-130)*SCALE},
          'size':{'w':133*SCALE,'h':135*SCALE},'source_size':{'w':FRAME_SIZE[0],'h':FRAME_SIZE[1]}}}},
    'tags':['magical','grotesque','squelch_family','void'],
    'authoring_description':'Void Squelch: massive quadruped with luminous lateral eyes, annular maw, animated void ruff and flowing monochrome carapace.',
    'animation_bindings':{k:{'animation':r,'events':[]} for k,r in {
        'default':'idle','locomotion.walk':'walk','locomotion.turnaround':'turnaround','interaction.talk':'talk',
        'combat.hurt':'hit','combat.death':'death'}.items()},
}

@dataclass(frozen=True)
class Pose:
    t:float=0.
    walk:float=0.
    gape:float=.35
    charge:float=0.
    reach:float=0.
    recoil:float=0.
    dead:float=0.
    alpha:float=1.


def pose(row,i,n):
    if row=='transform':row,i,n=arrival_source(i,n,'unfurl',20,8)
    t=frame_phase(i,n,row in LOOPS)
    if row in ('idle','front_idle','profile_idle','back_idle','turnaround'):
        return Pose(t if row!='turnaround' else 0.)
    if row=='walk':return Pose(t,walk=1.)
    if row in ('talk','front_talk'):
        return Pose(t,gape=smooth_track(t,[(0,.35),(.11,.72),(.21,.2),(.34,.83),(.45,.28),(.58,.72),(.72,.15),(.84,.68),(1,.35)]))
    if row in ('unfurl','notice'):
        q=smooth_track(t,[(0,0),(.25,.55),(.47,1),(.73,1),(1,0)])
        return Pose(t,gape=.35+.65*q,charge=q)
    if row in ('windup','attack_side'):
        ms=i*35
        if ms<490:
            q=smoothstep(ms/490)
            return Pose(t,gape=.35+.55*q,charge=q)
        q=smooth_track((ms-490)/560,[(0,0),(.15,1),(.34,1),(.80,0),(1,0)])
        return Pose(t,gape=.4+.6*q,charge=q,reach=q)
    if row=='hit':return Pose(t,recoil=math.sin(math.pi*t),gape=.7)
    if row=='death':
        d=smoothstep(min(1.,t/.83))
        return Pose(t,gape=.55*(1-d),dead=d,alpha=1-max(0.,t-.82)/.18)
    if row=='death_idle':return Pose(t,dead=1.,alpha=0.)
    raise ValueError(row)


def anchors(p):
    wave=math.sin(math.tau*p.t)
    bob=.95*wave*(1-p.walk)-2.2*math.sin(math.tau*p.t*2)**2*p.walk
    # The forequarters carry more mass; the skull reaches forward instead
    # of sitting above a humanoid chest. The feet stay on a separate floor.
    hip=(0.,LOGICAL_GROUND-72+bob+29*p.dead,-53-5*p.recoil)
    sh=(0.,LOGICAL_GROUND-123+bob+9*p.charge+13*p.recoil+55*p.dead,24+12*p.reach-8*p.recoil)
    head=(0.,sh[1]+0-9*p.charge+12*p.dead,sh[2]+55+11*p.reach)
    return hip,sh,head


def camera(yaw):return yaw_camera(yaw,LOGICAL_CX,depth_to_y=.035)


def limb_geometry(p,side,fore):
    hip,sh,_=anchors(p)
    a=sh if fore else hip
    root=(side*(44 if fore else 35),a[1]+(10 if fore else 1),a[2])
    phase=(0. if side>0 else .5)+(.0 if fore else .25)
    stride,lift=GAIT.foot_offset(p.t,phase)
    z=(55 if fore else -59)+stride*p.walk
    goal=(side*(57 if fore else 43),LOGICAL_GROUND-13-lift*p.walk,z)
    if fore:
        # The swipe lifts only one forepaw, leaving three support limbs.
        if side>0:goal=lerp_tuple(goal,(side*36.,LOGICAL_GROUND-50,123.),p.reach)
        goal=lerp_tuple(goal,(side*56.,LOGICAL_GROUND-13,73.),p.dead)
        lengths=(68.,62.);pole=(side*.75,.05,-1.)
    else:
        goal=lerp_tuple(goal,(side*51.,LOGICAL_GROUND-13,-70.),p.dead)
        lengths=(47.,40.);pole=(side*.70,-.10,1.)
    knee,tip=two_bone_ik_spatial(root,goal,*lengths,pole,fold_margin=.4,extension_margin=.4)
    return root,knee,tip


def segment(c,name,a,b,ra,rb,far,parent,upper):
    dx,dy=b[0]-a[0],b[1]-a[1]; length=max(.1,math.hypot(dx,dy)); L=max(4.,4*round(length/4))
    ang=math.degrees(math.atan2(-dx,dy))
    with c.part(name,at=a,degrees=ang,scale_y=length/L,parent=parent,key=('muscle',L,ra,rb,far,upper)):
        if c.cached:return
        rim='#808080' if far else '#e4e4e4'
        top=-min(ra*.72,18.);end=L+rb*.57
        left=[(-ra*.62,top),(-ra*.99,L*.09),(-ra*.83,L*.36),(-rb*1.04,L*.76),(-rb*.72,end)]
        right=[(ra*.71,top),(ra*1.03,L*.20),(ra*.83,L*.46),(rb*.92,L*.82),(rb*.64,end)]
        curve(c,left+right[::-1],BLACK)
        line(c,left[1:],rim,1.4 if not far else 1.)
        line(c,right[:4],rim,1.2 if not far else .8)
        # Interlocking dark muscle planes, with narrow reflective edges.
        curve(c,[(-ra*.48,top*.63),(-ra*.75,L*.11),(-ra*.53,L*.39),(-rb*.52,L*.70),
                 (-rb*.37,L*.92),(-rb*.17,L*.61),(-ra*.26,L*.30),(-ra*.14,L*.03)],MID if not far else DARK)
        curve(c,[(ra*.56,top*.2),(ra*.81,L*.17),(ra*.60,L*.43),(rb*.56,L*.72),
                 (rb*.20,L*.92),(rb*.32,L*.56),(ra*.31,L*.26)],DARK)
        line(c,[(-ra*.52,L*.02),(-ra*.59,L*.19),(-ra*.38,L*.36),(-rb*.48,L*.65)],'#767676' if not far else '#3d3d3d',1.35)
        line(c,[(ra*.72,L*.13),(ra*.66,L*.31),(rb*.69,L*.62)],'#393939',1.5)
        if upper:
            # Tapered, luminous seam rather than a hard mechanical joint.
            curve(c,[(-ra*.79,L*.10),(-ra*.63,L*.23),(-ra*.44,L*.29),(-ra*.60,L*.35),(-ra*.71,L*.23)],'#aeaeae' if not far else '#5b5b5b')
        c.oval((0,L),rb*.68,rb*.48,BLACK,None)


def draw_paw(c,name,tip,P,yaw,fore,far,parent):
    pos=P(tip);co=math.cos(math.radians(yaw));si=math.sin(math.radians(yaw))
    with c.part(name,at=pos,parent=parent,key=('paw',yaw,fore,far)):
        if c.cached:return
        rx=(24 if fore else 18); half=rx*(.68+.32*abs(co)); forward=22 if fore else 14
        dx=forward*si
        rim='#898989' if far else '#d9d9d9'
        # Weight-bearing pads. The claws are on the actual forward edge
        # of each paw, so they don't mirror independently of the skeleton.
        curve(c,[(-half,-7),(-half*.70,-15),(half*.45,-14),(half,-7),
                 (half+dx*.30,2),(half*.60+dx*.30,8),(-half*.56+dx*.25,8),(-half+dx*.2,2)],BLACK,rim,1.3)
        for j in sorted((-1,0,1),key=lambda j:-j*si):
            x=j*half*.67
            toe=x+dx*.58
            y=1.5+1.2*abs(j)*abs(si)
            curve(c,[(x-6,-9),(x+5,-11),(toe+6,y-3),(toe+5,y+3),(toe-5,y+4),(toe-7,y)],DARK,rim,.8)
            q=toe+dx*.35;point=(q+8*si,y+8.8)
            curve(c,[(toe-4.6,y-4.1),(toe+4.0,y-6.8),(q+5.3,y-1),point,(q-3.2,y+2.5)],'#909090' if far else '#e4e4e4',rim,.8)
            line(c,[(toe-1.7,y),(q+.2,y+2),point],WHITE if not far else '#bdbdbd',.85)


def draw_limb(c,p,side,fore,yaw,P,far):
    name=('left' if side<0 else 'right')+('_fore' if fore else '_hind')
    a,b,d=limb_geometry(p,side,fore);pa,pb,pd=map(P,(a,b,d))
    radii=(34.,23.,14.) if fore else (30.,17.,11.)
    segment(c,name+'_upper',pa,pb,*radii[:2],far,'torso',True)
    segment(c,name+'_lower',pb,pd,*radii[1:],far,name+'_upper',False)
    draw_paw(c,name+'_paw',d,P,yaw,fore,far,name+'_lower')


def draw_torso(c,p,yaw,P):
    hip,sh,_=anchors(p);a,b=P(hip),P(sh)
    center=((a[0]+b[0])/2,(a[1]+b[1])/2)
    s=math.sin(math.radians(yaw));q=abs(s);sgn=1 if s>=0 else -1
    w=math.hypot(73*math.cos(math.radians(yaw)),88*s)
    h=58-19*round(p.dead*8)/8
    with c.part('torso',at=center,key=('torso',yaw,round(p.dead*8)/8)):
        if c.cached:return
        def Q(x,y):return (sgn*x*w,y*h)
        def S(points,col,edge=None,sw=1.4):curve(c,[Q(*v) for v in points],col,edge,sw)
        def L(points,col,sw=1.2):line(c,[Q(*v) for v in points],col,sw)
        # Continuous low back, raised shoulder dome and broad haunches.
        S([(-1,.12),(-.96,-.37),(-.70,-.81),(-.26,-.97),(.07,-1.14),(.54,-1.17),(.88,-.85),(1,-.32),
           (.91,.35),(.56,.78),(.13,.88),(-.31,.73),(-.73,.81),(-.98,.53)],BLACK,'#e6e6e6',1.7)
        S([(-.92,-.26),(-.65,-.66),(-.22,-.78),(.14,-.96),(.52,-1.04),(.73,-.80),(.38,-.65),(.04,-.42),(-.37,-.35),(-.76,.08)],DARK)
        S([(-.76,-.16),(-.55,-.52),(-.20,-.56),(.02,-.32),(-.05,.06),(-.39,.32),(-.72,.39)],MID)
        S([(.16,-.70),(.49,-.86),(.83,-.67),(.87,-.37),(.69,.02),(.38,.25),(.21,.12),(.37,-.30)],DARK)
        S([(-.73,.42),(-.39,.29),(.05,.51),(.48,.36),(.73,.10),(.65,.48),(.32,.70),(-.07,.72),(-.48,.66)],DEEP)
        L([(-.85,-.40),(-.62,-.71),(-.27,-.85),(.08,-.98),(.44,-1.06),(.73,-.94)],'#a8a8a8',2.2)
        S([(-.87,-.20),(-.79,-.51),(-.51,-.64),(-.24,-.55),(-.19,-.31),(-.36,-.23),(-.61,-.38)],DEEP)
        L([(-.80,-.49),(-.59,-.60),(-.38,-.54),(-.26,-.37)],'#757575',1.4)
        S([(.02,-.57),(.24,-.91),(.55,-.97),(.78,-.75),(.80,-.51),(.62,-.37),(.50,-.54),(.30,-.68)],BLACK)
        L([(.12,-.66),(.33,-.87),(.53,-.88),(.73,-.69)],'#969696',1.9)
        L([(-.69,.18),(-.48,-.08),(-.22,-.23),(.02,-.38)],'#575757',1.2)
        L([(.30,-.70),(.55,-.68),(.74,-.45),(.73,-.17)],'#6c6c6c',1.8)
        # Irregular hollow discontinuities, stretched along the spine.
        for x,y,r in [(-.55,-.38,.10),(-.12,-.77,.065),(.49,-.83,.13)]:
            S([(x-r,y-.17),(x-r*.5,y-.28),(x+r*.38,y-.23),(x+r,y-.07),(x+r*.35,y+.17),(x-r*.4,y+.14)],'#d6d6d6')
            S([(x-r*.68,y-.14),(x-r*.28,y-.22),(x+r*.45,y-.17),(x+r*.61,y-.04),(x+r*.12,y+.1),(x-r*.38,y+.08)],BLACK)
            L([(x+r*.48,y-.18),(x+r*1.25,y-.31),(x+r*1.42,y-.44)],'#9c9c9c',.9)


def glow_part(c,radius=2.6,strength=.55):
    """Soft achromatic halo under the painted local organ, not a floor shadow."""
    art=c.local.image
    alpha=art.getchannel('A').filter(ImageFilter.GaussianBlur(radius*c.s))
    halo=Image.new('RGBA',art.size,(255,255,255,0))
    halo.putalpha(alpha.point(lambda a:round(a*strength)))
    halo.alpha_composite(art)
    c.local.image=halo


def draw_wisps(c,p,yaw,P):
    hip,sh,_=anchors(p)
    # Black ribbons rise from the shoulder and curl backward, like the
    # material of the beast is unravelling. Each has its own phase and root.
    data=[(-31,-51,-41,45,37), (29,-25,-56,49,48),(-16,7,-63,62,55), (39,35,-49,44,47),(-40,-68,-29,32,41)]
    for j,(x,z,dy,le,sweep) in enumerate(data):
        r=(x,(hip[1]+sh[1])/2+dy,z);pos=P(r)
        w=math.sin(math.tau*p.t+j*1.53)
        bend=round((w*6+5*p.charge)*2)/2
        co=math.cos(math.radians(yaw));si=math.sin(math.radians(yaw))
        # Project a fixed anatomical backward/outward curl into the view.
        # Continuous across front/three-quarter/profile, no sign flip.
        k=round((.68*(1 if x>0 else -1)*co-si)*16)/16
        dead=round(p.dead*8)/8
        with c.part(f'wisp_{j}',at=pos,degrees=k*(5+4*w),parent='torso',key=('wisp',j,bend,k,dead)):
            if c.cached:continue
            L=le*(1-.60*dead);S=sweep*(1-.45*dead);turn=min(1.,abs(k))
            knots=[(0,13),(-5*k,-L*.14),(-6*k,-L*.40),(S*.27*k,-L*.68),
                   (S*.66*k,-L*.91+bend*.6),
                   (S*(.96+.05*math.sin(j*2))*k,-L*(1.-.14*turn)+bend),
                   (S*.83*k,-L*(1.05-.35*turn)+bend)]
            mid=catmull_rom_path(knots,closed=False,steps=8)
            l=[];rr=[]
            for i,(px,py) in enumerate(mid):
                t=i/(len(mid)-1); aa=mid[max(0,i-1)];bb=mid[min(len(mid)-1,i+1)]
                dx,dy=bb[0]-aa[0],bb[1]-aa[1];d=max(.001,math.hypot(dx,dy))
                w0=13*(1-t)**1.18+.38
                l.append((px-dy/d*w0,py+dx/d*w0));rr.append((px+dy/d*w0,py-dx/d*w0))
            c.poly(l+rr[::-1],BLACK,'#d6d6d6',1.15)
            c.poly(l[3:-2]+[(mid[i][0]*.7+l[i][0]*.3,mid[i][1]*.7+l[i][1]*.3)
                               for i in range(len(mid)-3,2,-1)],DARK,None)
            line(c,l[5:-1],WHITE,1.25)
            glow_part(c,2.2,.52)


def draw_ruff(c,p,yaw,P):
    _,sh,h=anchors(p);co=math.cos(math.radians(yaw));si=math.sin(math.radians(yaw));base=P((0,h[1]+23,h[2]-23))
    width=math.hypot(49*co,24*si)
    # A scalloped lower-neck membrane. Projected as a single contiguous
    # local organ so the overlap of the folds does not create seams.
    spread=round(p.charge*8)/8; wave=round(math.sin(math.tau*p.t)*2)/2
    with c.part('ruff',at=base,parent='torso',key=('ruff',yaw,spread,wave)):
        if c.cached:return
        ext=12*spread
        outer=[];inner=[]
        for i in range(81):
            a=math.radians(-18+216*i/80)
            k=1+.09*math.cos(a*11+wave*.18)
            outer.append(((width+16+ext)*math.cos(a)*k,(31+ext)*math.sin(a)*k))
            inner.append(((width-9)*math.cos(a),14*math.sin(a)-7))
        c.poly(outer+inner[::-1],'#424242','#e9e9e9',1.7)
        # Continuous folds radiate from the neck to the lit free rim.
        for j in range(9):
            a=math.radians(-8+196*j/8);d=.16
            def Q(a,t):
                k=1+.09*math.cos(a*11+wave*.18)
                return ((width-9+(25+ext)*t)*math.cos(a)*(1+(k-1)*t),(-7+14*math.sin(a))*(1-t)+(31+ext)*math.sin(a)*k*t)
            curve(c,[Q(a-d,.14),Q(a-.13,.59),Q(a-.08,.92),Q(a,.99),Q(a+.15,.89),Q(a+.08,.49),Q(a+.05,.10)],'#797979')
            line(c,[Q(a-.07,.35),Q(a-.08,.70),Q(a,.99)],'#f1f1f1',1.55)
        line(c,outer,'#ffffff',1.6)
        glow_part(c,1.65,.45)


def draw_head(c,p,yaw,P,depth):
    _,sh,h=anchors(p);pos=P(h);co=math.cos(math.radians(yaw));si=math.sin(math.radians(yaw));q=abs(si)
    sign=1 if si>=0 else -1
    gape=round(p.gape*10)/10; power=round(p.charge*8)/8
    w=math.hypot(61*co,45*si); faceforward=26*q
    # Construct actual lateral eye locations from a skull-local surface.
    # The face projects as a continuous shape; far eyes vanish on occlusion.
    eye_records=[]
    for side in (-1,1):
        vis=co*.38-side*si*.92
        if vis<=.035:continue
        pt=(side*55,h[1]-11,h[2]+8)
        e=P(pt);ex,ey=e[0]-pos[0],e[1]-pos[1]
        eye_records.append((depth(pt),ex,ey,10.0+7.0*vis,16.2,side))
    with c.part('head',at=pos,parent='torso',key=('head',yaw,gape,power,round(p.dead*8)/8)):
        if c.cached:return
        def Q(x,y):return (sign*x,y)
        def S(points,col,edge=None,sw=1.4):curve(c,[Q(*v) for v in points],col,edge,sw)
        def L(points,col,sw=1.2):line(c,[Q(*v) for v in points],col,sw)
        # In contrast to the near-black carapace, the skull has a pale
        # continuous mask; the far sides carry the glowing eyes.
        shell=[(-w,-7),(-w*.92,-25),(-w*.57,-36),(-.09*w,-39),(.49*w,-34),(.87*w,-19),
               (w+faceforward*.35,-1),(w*.78+faceforward*.28,22),(.36*w+faceforward*.3,34),
               (-.13*w,35),(-w*.62,24),(-w*.92,10)]
        S(shell,'#565656','#e8e8e8',1.5)
        # Nested surface shading is drawn inside the same skull shape. The
        # highlight sweeps over the brow and dies away toward the neck.
        for j in range(1,19):
            t=j/18; k=1-.49*t
            g=round(86+92*t**.70)
            S([(x*k-w*.10*(1-k),y*k-25*(1-k)) for x,y in shell],(g,g,g,255))
        S([(-w*.85,4),(-w*.60,18),(-w*.27,29),(.13*w,31),(.52*w+faceforward*.2,21),
           (.76*w,8),(.50*w,26),(.18*w,36),(-.25*w,33),(-.68*w,22)],'#414141')
        L([(-w*.67,-25),(-w*.23,-36),(.18*w,-37),(.52*w,-30)],'#e1e1e1',1.4)
        # Inky streaks beneath the lateral sockets flow into the jaw.
        for _,ex,ey,rx,ry,side in eye_records:
            xx=ex*sign
            S([(xx-rx*.78,ey+ry*.5),(xx-rx*.29,ey+ry*.90),(xx+rx*.42,ey+ry*.74),
               (xx+rx*.27,ey+ry*1.4),(xx-rx*.20,ey+ry*1.67),(xx-rx*.38,ey+ry*1.16)],'#303030')
        # The mouth is a puckered, annular organ, not a normal horizontal jaw.
        # Seen from the side the annulus foreshortens continuously.
        mx=faceforward+7*q;my=14+5*gape
        mw=(20+9*gape)*(.37+.63*abs(co));mh=19+11*gape
        # Soft asymmetric puckered rim and dark throat. Unlike a perfect
        # turbine, the muscular segments and teeth are of varying lengths.
        angles=[math.tau*j/13+.035*math.sin(j*7) for j in range(13)]
        def R(k,t):
            distort=1+.035*math.sin(t*3+.7)+.035*math.cos(t*5)
            return Q(mx+k*mw*math.cos(t)*distort,my+k*mh*math.sin(t)*distort)
        curve(c,[R(1.20,math.tau*j/64) for j in range(64)],'#777777','#c7c7c7',1.1)
        curve(c,[R(1.02,math.tau*j/64) for j in range(64)],'#1e1e1e','#4a4a4a',.8)
        for j,a in enumerate(angles):
            k=.64+.055*math.sin(j*2.4)
            curve(c,[R(1.08,a-.18),R(1.13,a),R(1.03,a+.19),R(.84,a+.12),R(k,a),R(.86,a-.13)],'#737373' if j%2 else '#929292','#333333',.65)
            line(c,[R(1.07,a-.04),R(.91,a-.075),R(.80,a-.04)],'#c2c2c2',1.15)
            # The tooth projects into the void, with irregular size and bend.
            fang=.40 if j in (2,5,8,11) else .50+.035*math.cos(j*2.4)
            curve(c,[R(k+.12,a-.09),R(k+.09,a+.08),R(fang,a+.035),R(k,a-.02)],'#f2f2f2','#8a8a8a',.5)
        # Eye sockets are broad organically shaped dark recesses, not concentric
        # mechanical rings. White cores fade gradually through a luminous halo.
        for _,ex,ey,rx,ry,side in sorted(eye_records):
            ry*=1-.8*round(p.dead*8)/8;rx*=1-.4*round(p.dead*8)/8
            if ry<2:continue
            a=side*12*abs(co)
            c.oval((ex,ey),rx+4,ry+3,'#353535','#a0a0a0',1.,a)
            c.oval((ex+.7,ey+.8),rx+1.6,ry+1.2,BLACK,None,angle=a)
            for j in range(22):
                t=j/21; radius=.90-.53*t
                g=round(18+237*t**1.7)
                c.oval((ex,ey-.8),rx*radius,ry*radius,(g,g,g,255),None,angle=a)
            c.oval((ex,ey-.8),rx*.36,ry*.37,WHITE,None,angle=a)
            # A reflected glint spills onto the adjacent pale brow.
            line(c,[(ex-side*rx*.67,ey-ry*.86),(ex,ey-ry*1.08),(ex+side*rx*.6,ey-ry*.88)],'#d1d1d1',1.0)
        if power>.2:
            # Pulse filaments sprout from the muzzle, not a separate projectile.
            for j in range(5):
                a=math.tau*j/5+.2
                st=Q(mx+(mw+4)*math.cos(a),my+(mh+4)*math.sin(a))
                en=Q(mx+(mw+5+10*power)*math.cos(a+.10),my+(mh+5+12*power)*math.sin(a+.10))
                line(c,[st,((st[0]+en[0])/2+2,(st[1]+en[1])/2-3),en],WHITE,1.3)


def view_frame(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True);P,depth=camera(yaw)
    hip,sh,h=anchors(p)
    records=[]
    for fore in (False,True):
        for side in (-1,1):
            a,b,d=limb_geometry(p,side,fore)
            records.append((depth(a)*.65+depth(d)*.35,side,fore))
    rear=math.cos(math.radians(yaw))<-.65
    # Sort complete limb chains around the trunk, not each muscle independently.
    back=[];front=[]
    for dep,side,fore in sorted(records):
        is_front=fore if abs(math.sin(math.radians(yaw)))<.2 else (dep>depth(tuple((a+b)/2 for a,b in zip(hip,sh))))
        if rear:is_front=not fore
        (front if is_front else back).append((dep,side,fore))
    draw_wisps(c,p,yaw,P)
    for _,side,fore in back:draw_limb(c,p,side,fore,yaw,P,True)
    if rear:
        # The skull and the neck are occluded by the great dorsal mass.
        draw_ruff(c,p,yaw,P)
        draw_torso(c,p,yaw,P)
    else:
        draw_torso(c,p,yaw,P)
    for _,side,fore in front:draw_limb(c,p,side,fore,yaw,P,False)
    if not rear:
        draw_ruff(c,p,yaw,P)
        draw_head(c,p,yaw,P,depth)
    im=c.finish()
    return rigdoc.faded_canvas(im,max(0.,p.alpha)) if p.alpha<.999 else im


def _render_frame(row,i,n):
    left=row in MIRROR_OF; row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else (
        180. if row.startswith('back_') else 0. if row.startswith('front_') else
        (88. if row.startswith('profile_') else SIDE_YAW)*(-1 if left else 1))
    return view_frame(pose(row,i,n),yaw)

TRACK_PARENTS={'head':'torso','ruff':'torso',**{f'wisp_{j}':'torso' for j in range(5)}}
for side in ('left','right'):
    for limb in ('fore','hind'):
        n=side+'_'+limb
        TRACK_PARENTS.update({n+'_upper':'torso',n+'_lower':n+'_upper',n+'_paw':n+'_lower'})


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
