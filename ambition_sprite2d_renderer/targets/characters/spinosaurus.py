"""Spinosaurus: a long-snouted, sail-backed theropod with a deep swimming tail.

The reconstruction is stylized and deliberately does not settle disputed
posture or aquatic-locomotion hypotheses. Reuse sagittal contact IK, limb
rasters and the continuous axial contour utilities.
"""
from dataclasses import replace
import math
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase, smooth_track, lerp_point
from ...authoring.surface_gait import Gait
from ._heavy_quadruped import HeavyArt, Anatomy, Coat, LegPose, Pose, blend, projection, shape, line
from ._quadruped_contours import articulated, sweep
from ._scorpion_parts import tail_chain
from ._small_mammals import rows
from . import _art_cast_kit as K

TARGET_NAME='spinosaurus'
COAT=Coat('#657c75','#95a58e','#405d5b','#4d6561','#748880','#303c38')
BELLY='#d1be95'; SAIL='#b2674d'; SAIL_L='#dfb080'; SAIL_D='#875041'; HORN='#e9dcc0'
ANATOMY=Anatomy(82.,-30.,41.,22.,(40.,43.),(24.,28.),(24.,13.,7.),(10.,6.5,4.5),10.,
    Gait(25,.72,10.,'cosine'),Gait(36,.56,14.,'cosine'),COAT,(173,86,367,300))
META=K.enemy_metadata(TARGET_NAME,'Spinosaurus','BeastBiped','Large','Heavy','Walk',
    ['animal','dinosaur','theropod','no_hands'],'A sail-backed, long-snouted theropod with a deep tapering tail and hooked foreclaws.')
META['tags']=['animal','dinosaur','prehistoric']
META['actions']={'default_preset':'peaceful'}
META['animation_bindings'].update({'locomotion.run':{'animation':'run','events':[]},'locomotion.swim':{'animation':'swim','events':[]},'action.melee.primary':{'animation':'attack_side','events':[]}})

class SpinosaurusArt(HeavyArt):
    SAGITTAL_LEGS=True
    FRAME_SIZE=(540,334);CENTER=290.;GROUND=302.
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('swim',20,65)])
    def leg_root_height(self,leg):return -6. if leg.kind=='hind' else -1.
    def gait_phase(self,p,leg):return 0. if leg.side==1 else .5

    def pose(self,row,i,n):
        t=frame_phase(i,n,row in ('idle','walk','run','swim')); a=math.tau*t
        if row=='idle':return Pose(bob=math.sin(a),nod=2*math.sin(a),tail=5*math.sin(a-.4),eye='shut' if i==9 else 'open')
        if row in ('walk','run'):
            k=1. if row=='walk' else 1.6
            return Pose(phase=t,charge=row=='run',bob=k*math.cos(2*a),tilt=1.5*k*math.sin(a),nod=3*math.sin(a),tail=9*math.sin(a-.7))
        if row=='turnaround':return Pose()
        if row=='notice':
            k=math.sin(math.pi*t);return Pose(nod=-15*k,gape=.2*k,eye='wide',tail=-7*k)
        if row=='windup':return Pose(bob=5.,tilt=4.,nod=-10.,gape=.75,eye='narrow')
        if row=='attack_side':
            k=math.sin(math.pi*t)**2;return Pose(dx=7*k,bob=3*k,tilt=4*k,nod=14*k,gape=smooth_track(t,[(0,.7),(.3,1),(.51,.08),(1,0)]),paw=k,eye='narrow')
        if row=='hit':
            k=math.sin(math.pi*t);return Pose(dx=-5*k,bob=3*k,nod=-12*k,eye='shut')
        if row=='death':
            k=smooth_track(t,[(0,0),(.8,1),(1,1)]);return Pose(bob=32*k,tilt=8*k,nod=15*k,fold=k,tail=10*k,eye='shut',fade=1-max(0,t-.8)/.2)
        if row=='swim':return Pose(phase=t,bob=-9+2*math.sin(a),tilt=2*math.sin(a),nod=2*math.cos(a),tail=23*math.sin(a-.4),snort=1.)
        raise ValueError(row)

    def leg_pose(self,p,leg,yaw):
        if leg.kind=='hind' and not p.snort:return super().leg_pose(p,leg,yaw)
        root=add((p.dx,p.bob),rot((leg.x,self.leg_root_height(leg)),p.tilt))
        if leg.kind=='fore':
            # The elbow points backward and the clawed hand curls inward.
            swing=4*math.sin(math.tau*(p.phase or 0)+leg.side*math.pi/2) if p.phase is not None else 0.
            local=(leg.x+10+swing+12*p.paw,35-10*p.paw-9*p.snort)
            pitch=24-17*p.paw
            bend=-1.
        else:
            a=math.tau*(p.phase+(0 if leg.side==1 else .5))
            local=(leg.x-12+8*math.sin(a),45+5*math.cos(a));pitch=-18.;bend=1.
        target=add((p.dx,p.bob),rot(local,p.tilt));P=projection(yaw)
        j,a,f=articulated(root,target,leg.lengths,(2.8,7.),bend,pitch)
        Q=lambda q:add(self.rest_origin(yaw),P(q[0],leg.z,q[1]))
        return LegPose(Q(root),Q(j),Q(a),Q(f),Q(target),pitch*math.cos(math.radians(yaw)))

    def draw_tail(self,c,p,yaw):
        root=(-52.,0.,-7.); at=self.body_point(p,yaw,root)
        # Deeper dorsal/ventral tail profile, rather than a crocodile's thin whip.
        angles=(-174.,-178.,-182.,-185.,-187.,-189.)
        bones=tail_chain(root,(25.,28.,29.,29.,25.,19.),tuple(a+p.tail*(.25+.15*i) for i,a in enumerate(angles)))
        az=math.radians(12.+p.tail*.40)
        def Q(q):
            x,_,y=q;dx=x-root[0];return sub(self.body_point(p,yaw,(root[0]+dx*math.cos(az),dx*math.sin(az),y)),at)
        pts=[Q(q) for q in bones];w=tuple(r*(1-.62*math.sin(math.radians(yaw))**1.3) for r in (25,27,25,21,14,6,1.2))
        contour=sweep(pts,w);n=len(contour)//2;lo,hi=contour[:n],contour[n:][::-1]
        with c.part('tail',at=at,parent='torso',key=('tail',yaw,p.tilt,p.tail)):
            c.poly(contour,COAT.base,None)
            c.poly([lerp_point(x,y,.30) for x,y in zip(lo,hi)]+lo[::-1],COAT.shade,None)
            line(c,[lerp_point(x,y,.65) for x,y in zip(lo[2:-3],hi[2:-3])],COAT.light,1.5)
            # The root enters the rump. Do not ink a cap across it.
            c.line(contour[2:-2],COAT.ink,1.7)

    def draw_torso(self,c,p,yaw):
        B=lambda a,b:blend(a,b,yaw);P=projection(yaw)
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            # One connected sail between the rays; no separate plated fins.
            rays=((-61,-15,-38),(-47,-28,-75),(-30,-32,-107),(-11,-33,-122),(9,-32,-116),(29,-26,-98),(45,-19,-65),(56,-12,-32))
            def R(x,y,z):return P(x,z,y)
            tips=[R(x,top,1.8) for x,_,top in rays];base=[R(x,b,5.2) for x,b,_ in rays]
            back=[R(x,top,-1.8) for x,_,top in rays];bb=[R(x,b,-5.2) for x,b,_ in rays]
            shape(c,back+bb[::-1],SAIL_D,COAT.ink,1.2)
            c.poly(back+tips[::-1],SAIL_D,COAT.ink,.8)
            shape(c,tips+base[::-1],SAIL,COAT.ink,1.7)
            for i in range(1,len(rays)-1):
                a=base[i];b=tips[i];line(c,[a,lerp_point(a,b,.6),b],SAIL_D,1.8)
                if i<len(rays)-2:
                    x,y=base[i+1];u,v=tips[i+1]
                    c.poly([lerp_point(a,b,.52),lerp_point(a,b,.75),lerp_point((x,y),(u,v),.73),lerp_point((x,y),(u,v),.50)],SAIL_L,None)
            outline=B([(-70,-8),(-60,-28),(-38,-36),(-14,-33),(17,-31),(42,-26),(61,-15),(65,8),(46,27),(15,30),(-17,32),(-48,24),(-65,11)],
                      [(-27,-7),(-26,-26),(-14,-36),(0,-37),(16,-35),(26,-27),(32,-13),(32,9),(24,27),(8,32),(-10,32),(-24,24),(-30,11)])
            shape(c,outline,COAT.base,COAT.ink,1.8)
            shape(c,B([(-61,-13),(-38,-30),(-13,-27),(16,-25),(41,-21),(54,-11),(31,-8),(2,-13),(-25,-14),(-50,-5)],
                      [(-23,-12),(-13,-30),(0,-31),(13,-29),(24,-22),(28,-11),(15,-8),(0,-12),(-14,-13),(-22,-5)]),COAT.light)
            shape(c,B([(-55,8),(-33,14),(-6,17),(23,15),(51,6),(55,14),(38,25),(12,28),(-19,29),(-47,21)],
                      [(-24,8),(-14,15),(0,18),(14,15),(25,6),(27,14),(20,26),(7,30),(-10,29),(-22,21)]),BELLY)
            for x,y,r in [(-44,-9,5),(-25,-15,6),(-6,-11,4),(13,-13,6),(32,-7,5),(47,-4,3),(-28,5,4),(-10,4,3)]:
                x*=math.cos(math.radians(yaw));c.oval((x,y),r,r*.48,COAT.shade,None,angle=-12)

    def draw_head(self,c,p,yaw):
        P=projection(yaw);B=lambda a,b:blend(a,b,yaw)
        # Neck contour follows the jaw pivot with a generous overlapping base.
        a=self.body_point(p,yaw,(39.,0.,-10.)); at=self.body_point(p,yaw,(81.,0.,-27.)); ang=p.tilt+p.nod
        delta=sub(at,a);center=[(0.,0.),(delta[0]*.36,delta[1]*.25),(delta[0]*.70,delta[1]*.79),delta]
        with c.part('neck',at=a,parent='torso',key=('neck',yaw,p.tilt)):
            o=sweep(center,(22,19,13,12));n=len(o)//2
            c.poly(o,COAT.base,None)
            # The ventral stripe continues from the chest to the jaw.
            c.poly([lerp_point(x,y,.49) for x,y in zip(o[:n],o[n:][::-1])]+o[n:],BELLY,None)
            line(c,[lerp_point(x,y,.19) for x,y in zip(o[9:n-3],o[n:][::-1][9:-3])],COAT.light,2.)
            c.line(o[13:n-3],COAT.ink,1.3);c.line(o[n+3:-13],COAT.ink,1.3)
        def Q(pt):return add(at,rot(pt,ang))
        jaw=B([(0,4)],[(0,5)])[0];j=Q(jaw)
        with c.part('jaw',at=j,degrees=ang+23*p.gape*math.cos(math.radians(yaw)),parent='head',key=('jaw',yaw,p.gape)):
            poly=B([(-7,-3),(13,-1),(32,0),(54,-1),(68,0),(70,5),(48,8),(18,10),(-5,8)],
                   [(-15,-3),(-7,-5),(0,-4),(8,-5),(15,-3),(15,4),(8,9),(0,10),(-12,8)])
            shape(c,poly,BELLY,COAT.ink,1.3)
            if p.gape>.12:
                for i in range(5):
                    x,y=B([(14+10*i,0)],[(-9+4.5*i,0)])[0];c.poly([(x-1.7,y),(x+1.7,y),(x,y-4)],HORN,COAT.ink,.5)
        with c.part('head',at=at,degrees=ang,parent='torso',key=('head',yaw,p.eye)):
            shape(c,B([(-17,0),(-13,-13),(-2,-20),(12,-17),(23,-10),(40,-8),(54,-7),(66,-11),(75,-6),(74,1),(62,5),(35,4),(16,8),(-6,12)],
                      [(-17,0),(-16,-15),(-8,-21),(0,-22),(8,-21),(14,-15),(18,-10),(20,-5),(18,2),(12,7),(5,10),(-5,10),(-12,7),(-17,4)]),COAT.base,COAT.ink,1.6)
            shape(c,B([(-11,-12),(0,-17),(14,-14),(24,-7),(51,-5),(67,-8),(68,-4),(35,-1),(10,-3)],
                      [(-13,-12),(-6,-17),(0,-18),(7,-16),(12,-10),(15,-5),(9,-2),(0,-3),(-10,-4)]),COAT.light)
            for i in range(7):
                x,y=B([(18+i*7.7,6)],[(-12+i*4.,7)])[0]
                c.poly([(x-1.7,y-1),(x+1.5,y-1),(x,y+2.8)],HORN,COAT.ink,.55)
            for s in ((1,) if yaw<37 else (-1,1)):
                x,y=B([(8,-11)],[(s*12,-11)])[0]
                if p.eye=='shut':line(c,[(x-3,y),(x,y+1),(x+3,y)],COAT.ink,1.2)
                else:c.disk((x,y),3.6,'#d5a34e',COAT.ink,.9);c.oval((x+1,y),1.35,2.5,COAT.ink,None);c.disk((x-1,y-1.1),.7,HORN,None)
                nx,ny=B([(66,-5)],[(s*7,0)])[0];c.oval((nx,ny),2.1,1.1,COAT.ink,None)

    def draw_foot(self,c,name,at,angle,yaw,leg,near):
        col=COAT.base if near else COAT.far;B=lambda a,b:blend(a,b,yaw)
        with c.part(name+'_foot',at=at,degrees=angle,parent=name+'_lower',key=('foot',yaw,leg.kind,near)):
            if leg.kind=='hind':
                shape(c,B([(-8,-9),(1,-11),(8,-6),(16,-1),(16,4),(6,6),(-8,3)],
                          [(-10,-8),(0,-11),(10,-8),(12,0),(9,6),(0,7),(-10,5)]),col,COAT.ink,1.3)
                for j in range(3):
                    x,y=B([(11+j*2,1+j*1.2)],[((j-1)*7,4)])[0];shape(c,[(x-3,y-2),(x+3,y-2),(x+6,y+1),(x+1,y+4)],HORN,COAT.ink,.7)
            else:
                shape(c,B([(-5,-6),(0,-8),(6,-4),(7,4),(2,9),(-5,5)], [(-6,-5),(0,-8),(6,-5),(7,4),(0,8),(-7,4)]),col,COAT.ink,1.1)
                for j in range(3):
                    x,y=B([(1+j*2,3+j*1.8)],[((j-1)*4,5)])[0]
                    shape(c,[(x-1,y),(x+3,y),(x+6,y+5),(x+3,y+9),(x+1,y+10),(x+2,y+5)],HORN,COAT.ink,.7)

ART=SpinosaurusArt(TARGET_NAME,ANATOMY,META)
ART.TRACK_PARENTS['neck']='torso'
ART.TRACK_PARENTS['head']='torso'
ACTOR_METADATA=ART.ACTOR_METADATA
FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
