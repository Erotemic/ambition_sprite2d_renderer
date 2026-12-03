"""Natural small mammals on the existing quadruped part rig.

The species own the proportions, coat, paws and tail. Use the rat limb
painter, shared contact solver, and rabbit bound rather than a second rig.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math

from ...authoring.rig import add, sub, rotate_point as rot, lerp_point, frame_phase, smooth_track, smoothstep
from ...rigbuild.quadruped import WALK_PHASES
from ._lagomorph import gait_phase as rabbit_bound
from ._heavy_quadruped import HeavyArt, Anatomy, Coat, Pose, LegPose, Gait, shape, line, blend, projection
from ._quadruped_contours import articulated, sweep
from ._scorpion_parts import tail_chain
from . import _art_cast_kit as K


@dataclass(frozen=True)
class MammalPose(Pose):
    rear: float = 0.
    feed: float = 0.
    swim: float = 0.


def metadata(name, label, traits, desc, extra):
    meta = K.enemy_metadata(name,label,'Quadruped','Standard','Light','Walk',
                            ['animal','quadruped','no_hands',*traits],desc)
    meta['tags']=['animal',*traits]
    for key in ('run',*extra):
        if key=='swim' or key=='run':
            meta['animation_bindings']['locomotion.'+key]={'animation':key,'events':[]}
    return meta


def rows(extra):
    base=[('idle',12,100),('walk',16,70),('run',16,48),('notice',9,75),
          ('windup',8,50),('attack_side',14,45),('hit',6,65),('death',12,80),
          ('turnaround',9,65),*extra]
    mirrored={r+'~mirrored':r for r,_,_ in base}
    all_rows=base+[(r+'~mirrored',n,ms) for r,n,ms in base]
    return base,mirrored,all_rows,[r for r,_,_ in all_rows if not r.startswith('turnaround')]


class SmallMammalArt(HeavyArt):
    SAGITTAL_LEGS=True
    FRAME_SIZE=(300,220)
    CENTER=150.
    GROUND=198.
    HEAD_AT=(28.,0.,-16.)
    BELLY='#e4cfb4'
    PAW='#685345'
    NOSE='#302827'
    EAR='#b4877e'
    REAR_PITCH=42.
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('feed',16,90)])

    def __init__(self,name,anatomy,meta):
        super().__init__(name,anatomy,meta)
        self.TRACK_PARENTS.update({'ear_-1':'head','ear_+1':'head'})

    def gait_phase(self,p,leg):
        return WALK_PHASES[('near_' if leg.side==1 else 'far_')+leg.kind]

    def pose(self,row,i,n):
        t=frame_phase(i,n,row in ('idle','walk','run','feed','swim')); w=math.tau*t
        if row=='idle':
            return MammalPose(bob=.6*math.sin(w),nod=2*math.sin(w*2),ear=4*math.sin(w),tail=6*math.sin(w),eye='shut' if i in (8,9) else 'open')
        if row in ('walk','run'):
            run=row=='run'
            return MammalPose(phase=t,charge=run,bob=(-2.8 if run else -1.1)*math.cos(2*w),tilt=(4 if run else 1.4)*math.sin(w),nod=2*math.sin(w),tail=10*math.sin(w-.7))
        if row=='turnaround':return MammalPose()
        if row=='notice':
            k=smooth_track(t,[(0,0),(.42,1),(1,.85)])
            return MammalPose(rear=k*.72,tilt=-self.REAR_PITCH*k*.72,bob=-3*k,nod=8*k,tail=-14*k,ear=-8*k,eye='wide')
        if row=='windup':return MammalPose(bob=4.,tilt=5.,nod=5.,tail=-15+4*math.sin(w),ear=-9,eye='narrow')
        if row=='attack_side':
            k=math.sin(math.pi*t)
            return MammalPose(dx=6*k,bob=2-5*k,tilt=3-8*k,nod=6*k,gape=k,tail=22*k,paw=k,eye='narrow')
        if row=='hit':
            k=math.sin(math.pi*t)
            return MammalPose(dx=-5*k,bob=-2*k,tilt=9*k,nod=-12*k,tail=18*k,ear=18*k,eye='shut')
        if row=='death':
            k=smooth_track(t,[(0,0),(.8,1),(1,1)])
            return MammalPose(bob=24*k,tilt=8*k,fold=k,nod=15*k,tail=30*k,eye='shut',fade=1-max(0,t-.8)/.2)
        if row=='feed':
            return MammalPose(rear=1.,tilt=-self.REAR_PITCH,bob=-4.,nod=14+5*math.sin(w*2),feed=.65+.35*math.sin(w*3),tail=-8+4*math.sin(w),eye='shut' if i==10 else 'open')
        if row=='swim':return MammalPose(swim=1.,phase=t,bob=-3+1.2*math.sin(w),tilt=-2.,tail=9*math.sin(w-.8),nod=2*math.cos(w))
        raise ValueError(row)

    def leg_pose(self,p,leg,yaw):
        if not p.rear and not p.swim:return super().leg_pose(p,leg,yaw)
        P=projection(yaw)
        root=add((p.dx,p.bob),rot((leg.x,self.leg_root_height(leg)),p.tilt))
        base=self.a.height-6
        if p.swim:
            a=math.tau*(p.phase+self.gait_phase(p,leg)); back=1 if leg.kind=='hind' else -1
            local=(leg.x+back*4+12*math.cos(a),self.leg_root_height(leg)+18+7*math.sin(a))
            target=add((p.dx,p.bob),rot(local,p.tilt)); pitch=18*math.cos(a)
        elif leg.kind=='fore':
            # Keep the two paws close together below the mouth in a feeding
            # pose. Their goals are in the trunk frame, not at fixed pixels.
            x,y,z=self.HEAD_AT
            hold=(x+9, z+22-3*p.feed)
            goal=add((p.dx,p.bob),rot(hold,p.tilt))
            target=lerp_point((leg.x+3,base),goal,p.rear)
            pitch=-64*p.rear
        else:
            target=(leg.x+4*p.rear-2,base);pitch=0.
        knee,ankle,foot=articulated(root,target,leg.lengths,(2.8,7.),1 if leg.kind=='hind' else -1,pitch)
        # Project the solved sagittal chain as one unit. Its depth stays
        # fixed so its bone lengths and attachment points do not change.
        Q=lambda pt:add(self.rest_origin(yaw),P(pt[0],leg.z,pt[1]))
        return LegPose(Q(root),Q(knee),Q(ankle),Q(foot),Q(target),pitch*math.cos(math.radians(yaw)))

    def draw_foot(self,c,name,at,angle,yaw,leg,near):
        B=lambda a,b:blend(a,b,yaw); col=self.PAW if near else self.a.coat.far
        with c.part(name+'_foot',at=at,degrees=angle,parent=name+'_lower',key=('paw',yaw,leg.kind,near)):
            self.paint_paw(c,B,leg,col)

    def paint_paw(self,c,B,leg,col):
        edge=self.a.coat.ink
        shape(c,B([(-5,-6),(0,-8),(4,-4),(10,-1),(12,2),(10,5),(1,5),(-6,3)],
                  [(-5,-5),(-4,-8),(4,-8),(6,-4),(7,2),(5,5),(-5,5),(-7,2)]),col,edge,1.1)
        for j in range(3):
            x,y=B([(6+j*1.7,1+j*.8)],[((j-1)*3.6,2.5)])[0]
            line(c,[(x-1,y-2),(x,y+1)],edge,.75)
            c.poly([(x-.8,y+1),(x+.9,y+1),(x+.7,y+3)],'#ded2b9',edge,.55)

    def draw_head(self,c,p,yaw):
        B=lambda a,b:blend(a,b,yaw);P=projection(yaw);co=self.a.coat
        at=self.body_point(p,yaw,self.HEAD_AT);angle=p.tilt+p.nod
        def L(q):return add(at,rot(q,angle))
        for s in (-1,1):
            root=P(*self.ear_socket(s))
            with c.part(f'ear_{s:+d}',at=L(root),degrees=angle+s*(6+p.ear*.8),parent='head',key=('ear',yaw,s)):
                self.paint_ear(c,co)
        with c.part('head',at=at,degrees=angle,parent='torso',key=('head',yaw,p.eye,round(p.gape,3),round(p.feed,3))):
            self.paint_head(c,B,p,yaw)

    def ear_socket(self,s):return (-11.,s*10.,-15.)

    def paint_ear(self,c,co):
        shape(c,[(-7,4),(-9,-5),(-6,-13),(1,-15),(8,-10),(8,-3),(5,5)],co.base,co.ink,1.25)
        shape(c,[(-5,1),(-6,-5),(-3,-10),(2,-11),(5,-5),(4,0)],self.EAR)
        line(c,[(-5,-7),(-3,-11),(1,-12)],co.light,1.)

    def eyes(self,c,B,p,yaw,side=(8,-7),front=10.,r=4.4):
        co=self.a.coat
        for s in (-1,1):
            if s==-1 and yaw<35:continue
            x,y=B([side],[(s*-front,-7)])[0]
            if s==-1:x=lerp_point((side[0]+8,side[1]),(front,-7),math.sin(math.radians(yaw)))[0]
            if p.eye=='shut':line(c,[(x-r,y),(x,y+1.2),(x+r,y)],self.NOSE,1.25)
            else:
                rx=r*(.75 if s==-1 and yaw<65 else 1.)
                c.oval((x,y),rx,r*(1.10 if p.eye=='wide' else .92),self.NOSE,co.ink,.8)
                c.oval((x-.25*rx,y-r*.3),rx*.30,r*.26,'#e9e2d2',None)
                c.disk((x+rx*.33,y+r*.32),.6,'#ac9e8b',None)

    def snout(self,c,B,p,yaw,side,front,whiskers=True,teeth=False):
        co=self.a.coat;x,y=B([side],[front])[0]
        c.oval((x,y),3.2,2.2,self.NOSE,co.ink,.8)
        c.oval((x-.8,y-.65),1.1,.6,'#8d7770',None)
        if teeth:
            # Incisors emerge from the upper jaw, not the animated lower lip.
            for j in (-1,1):
                tx=x-4+j*1.8 if yaw<40 else x+j*2.2
                c.poly([(tx-2,y+5),(tx+1.8,y+5),(tx+1.65,y+11),(tx-1.7,y+11)],'#f0d7a0',co.ink,.85)
        line(c,[(x,y+1),(x-1,y+4),(x-6,y+6+p.gape*2)],co.ink,1.)
        if yaw>=45:line(c,[(x-1,y+4),(x+6,y+6+p.gape*2)],co.ink,1.)
        if whiskers:
            for s in ((1,) if yaw<45 else (-1,1)):
                px,py=B([(side[0]-6,side[1]+2)],[(s*8,front[1]+4)])[0]
                for j in range(3):
                    c.disk((px-s*(j%2)*1.7,py+j*1.3),.53,co.ink,None)
                    line(c,[(px,py+j),(px+s*7,py+j*2-2),(px+s*12,py+j*3-4)],'#cfc2af',.70)


class SquirrelArt(SmallMammalArt):
    HEAD_AT=(25.,0.,-19.)
    BELLY='#e2d5be'; PAW='#7f7063'; EAR='#b89b91'
    FRAME_SIZE=(300,236); GROUND=214.
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('feed',16,90),('jump',8,60)])

    def gait_phase(self,p,leg):
        if p.charge:return rabbit_bound(0.,leg.kind=='fore',leg.side==1)
        return super().gait_phase(p,leg)

    def pose(self,row,i,n):
        if row=='jump':
            t=frame_phase(i,n,False);k=math.sin(math.pi*t)
            return MammalPose(phase=t,charge=True,bob=-7*k,tilt=-8*math.sin(math.tau*t),tail=22*k,paw=.3*k)
        return super().pose(row,i,n)

    def draw_torso(self,c,p,yaw):
        co=self.a.coat;B=lambda a,b:blend(a,b,yaw)
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            shape(c,B([(-45,-6),(-41,-22),(-25,-30),(-7,-24),(10,-18),(26,-23),(36,-12),(36,3),(25,18),(7,21),(-12,15),(-31,22),(-43,13)],
                      [(-22,-6),(-20,-22),(-12,-29),(0,-26),(11,-22),(20,-22),(24,-12),(23,3),(17,18),(6,22),(-6,22),(-18,17),(-23,9)]),co.base,co.ink,1.55)
            shape(c,B([(-39,-10),(-29,-24),(-15,-24),(-1,-19),(13,-14),(27,-18),(31,-10),(13,-8),(-9,-12),(-29,-10)],
                      [(-19,-10),(-13,-23),(-5,-24),(5,-22),(13,-17),(19,-17),(20,-10),(10,-7),(-7,-10),(-15,-8)]),co.light)
            shape(c,B([(-36,9),(-17,4),(4,8),(18,6),(30,-4),(31,9),(23,17),(5,20),(-13,15),(-30,19)],
                      [(-17,7),(-12,0),(-4,-5),(7,-5),(17,0),(20,9),(13,18),(4,21),(-7,21),(-16,16)]),self.BELLY)
            for x,y in [(-29,-9),(-18,-16),(-7,-12),(8,-8),(-32,1)]:
                X=x*math.cos(math.radians(yaw));line(c,[(X-3,y-2),(X+1,y),(X+4,y+1)],co.shade,.8)

    def draw_tail(self,c,p,yaw):
        co=self.a.coat
        # The brush curls upward over the back. Its spine retains the same
        # lengths while the large fur envelope follows the bend.
        root=(-37.,0.,-5.)
        angles=(-147,-124,-99,-69,-35,-2,20)
        lengths=(17.,19.,22.,22.,18.,12.,7.)
        points=tail_chain((0.,0.,0.),lengths,tuple(a+p.tail*(.4+.6*i/6)-p.tilt*.82 for i,a in enumerate(angles)))
        at=self.body_point(p,yaw,root)
        azimuth=math.radians(-20.)
        pts=[sub(self.body_point(p,yaw,(root[0]+x*math.cos(azimuth),x*math.sin(azimuth),root[2]+y)),at) for x,z,y in points]
        front=math.sin(math.radians(yaw))
        widths=tuple(w*(1-.28*front) for w in (5.,10.,16.,20.,20.,15.,7.,.7))
        with c.part('tail',at=at,parent='torso',key=('brush',yaw,p.tail,p.tilt)):
            outline=sweep(pts,widths); n=len(outline)//2
            # Small directional fur locks interrupt the swept outline. The
            # silhouette still follows the continuous, shared curve.
            upper,lower=outline[:n],outline[n:][::-1]
            def locks(edge,opposite):
                result=[]
                for j,v in enumerate(edge):
                    if 12<j<n-5 and j%7 in (1,2):
                        u=opposite[j];d=math.dist(v,u)
                        if d>.1:
                            strength=2.1 if j%7==2 else .7
                            v=(v[0]+(v[0]-u[0])*strength/d,v[1]+(v[1]-u[1])*strength/d)
                    result.append(v)
                return result
            upper,lower=locks(upper,lower),locks(lower,upper)
            c.poly(upper+lower[::-1],co.base,co.ink,1.45)
            c.poly([lerp_point(a,b,.77) for a,b in zip(upper,lower)]+lower[::-1],co.shade,None)
            c.poly([lerp_point(a,b,.13) for a,b in zip(upper,lower)]+[lerp_point(a,b,.38) for a,b in zip(upper,lower)][::-1],co.light,None)
            for j in range(12,n-8,6):
                for f in (.24,.65):
                    v=lerp_point(upper[j],lower[j],f)
                    u=lerp_point(upper[j+5],lower[j+5],f-.08)
                    line(c,[v,u,lerp_point(upper[j+8],lower[j+8],f-.12)],co.shade,.75)
            line(c,upper+lower[::-1]+[upper[0]],co.ink,.85)

    def ear_socket(self,s):return (-8.,s*10.,-15.)

    def paint_ear(self,c,co):
        shape(c,[(-6,4),(-8,-4),(-7,-12),(-2,-17),(4,-16),(7,-10),(7,-3),(4,5)],co.base,co.ink,1.2)
        shape(c,[(-4,1),(-5,-5),(-3,-12),(2,-13),(4,-6),(3,0)],self.EAR)
        line(c,[(-5,-7),(-3,-13),(0,-14)],co.light,.9)

    def paint_head(self,c,B,p,yaw):
        co=self.a.coat
        shape(c,B([(-19,0),(-17,-13),(-8,-20),(3,-20),(13,-15),(18,-7),(26,-1),(27,5),(19,12),(7,16),(-6,14),(-17,9)],
                  [(-19,0),(-17,-13),(-9,-20),(0,-22),(9,-20),(17,-13),(20,-3),(20,5),(15,12),(5,16),(-5,16),(-15,11)]),co.base,co.ink,1.5)
        shape(c,B([(-15,-9),(-8,-16),(4,-17),(12,-11),(5,-7),(-7,-5)], [(-15,-9),(-8,-17),(0,-18),(8,-17),(15,-9),(0,-6)]),co.light)
        shape(c,B([(-8,7),(2,1),(12,1),(25,4),(19,11),(7,16),(-7,13)], [(-14,6),(-8,0),(0,3),(8,0),(14,6),(7,15),(-7,15)]),self.BELLY)
        self.eyes(c,B,p,yaw,side=(8,-8),front=10.,r=4.7)
        self.snout(c,B,p,yaw,(24,2),(0,3),teeth=p.feed>.2 or p.gape>.4)


class RaccoonArt(SmallMammalArt):
    HEAD_AT=(35.,0.,-14.)
    BELLY='#c9bbaa'; PAW='#494445'; EAR='#a38c83'; REAR_PITCH=28.
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('forage',16,85)])

    def pose(self,row,i,n):
        if row=='forage':
            t=frame_phase(i,n,True); w=math.tau*t
            return MammalPose(rear=.64,tilt=-18,bob=1,nod=24+6*math.sin(w),feed=.5+.5*math.sin(2*w),tail=6*math.sin(w))
        return super().pose(row,i,n)

    def draw_torso(self,c,p,yaw):
        co=self.a.coat;B=lambda a,b:blend(a,b,yaw)
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            shape(c,B([(-55,-3),(-51,-23),(-34,-32),(-15,-32),(9,-25),(31,-26),(46,-16),(49,3),(39,18),(16,24),(-12,23),(-37,21),(-52,12)],
                      [(-27,-3),(-25,-23),(-17,-32),(-4,-33),(8,-30),(19,-25),(28,-15),(30,3),(25,18),(12,25),(-7,25),(-22,20),(-28,12)]),co.base,co.ink,1.65)
            shape(c,B([(-48,-11),(-35,-25),(-15,-27),(4,-21),(24,-21),(38,-14),(28,-8),(5,-10),(-16,-13),(-35,-7)],
                      [(-23,-11),(-16,-25),(-5,-28),(6,-25),(18,-20),(24,-13),(15,-8),(4,-11),(-9,-14),(-20,-7)]),co.light)
            shape(c,B([(-48,7),(-30,14),(-6,16),(16,17),(35,10),(44,3),(39,18),(16,23),(-12,22),(-36,20)],
                      [(-24,7),(-17,13),(-6,17),(7,17),(18,12),(25,5),(22,18),(11,24),(-7,24),(-19,20)]),co.shade)
            for x,y in [(-38,-15),(-23,-20),(-5,-16),(15,-11),(31,-9),(-32,1),(-12,6),(10,4)]:
                X=x*math.cos(math.radians(yaw));line(c,[(X-4,y-1),(X,y+2),(X+4,y+2)],co.shade,1.)

    def draw_tail(self,c,p,yaw):
        co=self.a.coat;points=tail_chain((-44.,0.,-4.),(17.,19.,18.,16.,10.),
                          (-161+p.tail*.4,-170+p.tail*.65,-175+p.tail*.85,-157+p.tail,-137+p.tail))
        at=self.body_point(p,yaw,points[0]); az=math.radians(18.)
        pts=[sub(self.body_point(p,yaw,(-44+(x+44)*math.cos(az),(x+44)*math.sin(az),y)),at) for x,z,y in points]
        with c.part('tail',at=at,parent='torso',key=('ringtail',yaw,p.tail,p.tilt)):
            outline=sweep(pts,(7.,11.,12.,11.,8.,2.)); n=len(outline)//2
            a,b=outline[:n],outline[n:][::-1];c.poly(outline,co.base,co.ink,1.5)
            for lo,hi in ((.12,.25),(.36,.49),(.59,.72),(.84,1.)):
                i,j=round(lo*(n-1)),round(hi*(n-1))
                c.poly(a[i:j+1]+b[i:j+1][::-1],'#413c3c',None)
            line(c,[lerp_point(u,v,.24) for u,v in zip(a[2:-3],b[2:-3])],'#b5aa9c',.95)
            line(c,outline+[outline[0]],co.ink,.8)

    def paint_paw(self,c,B,leg,col):
        co=self.a.coat
        # Five long digits and a broad palm; the front paws are more
        # dexterous than the rear feet. No human glove or opposing thumb.
        shape(c,B([(-6,-6),(-1,-8),(5,-4),(8,0),(6,4),(0,5),(-6,3)],
                  [(-7,-5),(-4,-8),(3,-8),(7,-4),(7,2),(0,5),(-7,2)]),col,co.ink,1.)
        for j in range(5):
            base=B([(3.2+j*.55,-2+j*1.20)],[(-6+j*3,0)])[0]
            tip=B([(10+2*(1-abs(j-2)/3),-2+j*1.55)],[(-8+j*4,5.7-abs(j-2)*.45)])[0]
            line(c,[base,lerp_point(base,tip,.55),tip],co.ink,2.6)
            line(c,[base,tip],col,1.65)
            line(c,[lerp_point(base,tip,.85),add(tip,(.8,1.))],'#d3c7b5',.7)

    def paint_head(self,c,B,p,yaw):
        co=self.a.coat
        shape(c,B([(-22,-2),(-18,-16),(-7,-23),(6,-22),(17,-15),(22,-7),(32,1),(35,5),(23,11),(10,16),(-6,17),(-19,10)],
                  [(-24,-2),(-21,-16),(-11,-23),(0,-24),(11,-23),(21,-16),(25,-4),(26,4),(17,12),(7,16),(-7,16),(-18,12)]),co.base,co.ink,1.65)
        # Pale brow and cheek ruff wrap the two eye patches.
        shape(c,B([(-17,-8),(-11,-17),(2,-20),(16,-15),(24,-6),(15,-5),(5,-8),(-7,-5)],
                  [(-20,-8),(-11,-17),(0,-20),(11,-17),(20,-8),(12,-7),(0,-11),(-12,-7)]),'#ded7c8')
        shape(c,B([(-18,3),(-9,1),(2,4),(15,0),(29,2),(29,8),(20,13),(6,17),(-8,13),(-19,8)],
                  [(-23,3),(-13,0),(-6,1),(0,4),(6,1),(13,0),(23,3),(17,12),(0,17),(-17,12)]),'#ded7c8')
        for s in (-1,1):
            if s==-1 and yaw<35:continue
            side=[(-18,-5),(-8,-12),(6,-12),(19,-8),(27,-1),(16,3),(3,4),(-11,1)]
            front=[(s*1,-4),(s*7,-12),(s*15,-13),(s*23,-8),(s*23,0),(s*14,4),(s*6,2),(s*1,0)]
            if s==-1:side=[(16+(x-5)*.35,y*.78) for x,y in side]
            shape(c,B(side,front),'#423d3e')
        self.eyes(c,B,p,yaw,side=(10,-7),front=12.,r=3.6)
        self.snout(c,B,p,yaw,(30,3),(0,4))
        for s in (-1,1):
            if s==-1 and yaw<35:continue
            x,y=B([(-12,8)],[(s*18,10)])[0]
            line(c,[(x-4,y-2),(x,y+2),(x+4,y+1)],co.shade,.9)


class BeaverArt(SmallMammalArt):
    HEAD_AT=(39.,0.,-13.)
    BELLY='#bf9874'; PAW='#614637'; EAR='#a48071'; REAR_PITCH=30.
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('gnaw',16,80),('swim',16,65),('tail_slap',18,45)])

    def pose(self,row,i,n):
        t=frame_phase(i,n,row in ('gnaw','swim'));w=math.tau*t
        if row=='gnaw':
            return MammalPose(rear=.8,tilt=-24,bob=-1.,nod=10+5*math.sin(3*w),feed=.5+.5*math.sin(3*w),tail=-4.)
        if row=='tail_slap':
            a=smooth_track(t,[(0,0),(.33,50),(.45,52),(.56,-7),(.72,12),(1,0)])
            return MammalPose(tail=a,bob=2*math.sin(math.pi*t),nod=-5*math.sin(math.pi*t),eye='narrow')
        p=super().pose(row,i,n)
        if row=='death':return replace(p,bob=p.bob*.65)
        if row=='notice':return replace(p,tail=p.tail*.40)
        return p

    def draw_torso(self,c,p,yaw):
        co=self.a.coat;B=lambda a,b:blend(a,b,yaw)
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            shape(c,B([(-56,-5),(-50,-24),(-32,-36),(-9,-36),(15,-31),(36,-24),(48,-12),(49,5),(36,20),(13,28),(-13,29),(-38,23),(-53,11)],
                      [(-28,-5),(-25,-24),(-17,-35),(-6,-36),(8,-34),(20,-24),(28,-12),(30,5),(24,20),(10,28),(-9,28),(-24,22),(-28,11)]),co.base,co.ink,1.65)
            shape(c,B([(-47,-12),(-35,-27),(-12,-31),(8,-27),(28,-21),(40,-13),(25,-10),(1,-17),(-20,-15),(-38,-8)],
                      [(-24,-12),(-17,-26),(-7,-31),(6,-28),(17,-21),(24,-13),(15,-10),(4,-17),(-10,-15),(-20,-8)]),co.light)
            shape(c,B([(-48,7),(-26,11),(-4,15),(20,15),(41,5),(41,15),(29,23),(9,27),(-16,26),(-38,20)],
                      [(-23,7),(-15,11),(-4,15),(8,15),(21,5),(23,15),(16,23),(6,27),(-7,26),(-20,20)]),self.BELLY)
            for x,y in [(-37,-18),(-23,-23),(-7,-19),(10,-17),(26,-12),(-37,-1),(-20,4),(4,-3)]:
                X=x*math.cos(math.radians(yaw));line(c,[(X-3,y-2),(X,y),(X+4,y+1)],co.shade,1.)

    def draw_tail(self,c,p,yaw):
        # The paddle lies in a flattened anatomical plane. A modest roll
        # reveals the dorsal scales in side view; the slap rotates its root.
        co=self.a.coat;root=(-46.,0.,10.);at=self.body_point(p,yaw,root)
        pitch=math.radians(p.tail-10-p.tilt+12*p.rear); roll=math.radians(24.)
        def Q(x,z,thick=0.):
            dz=z*math.cos(roll)-thick*math.sin(roll);dy=z*math.sin(roll)+thick*math.cos(roll)
            xx=x*math.cos(pitch)-dy*math.sin(pitch); yy=x*math.sin(pitch)+dy*math.cos(pitch)
            return sub(self.body_point(p,yaw,(root[0]+xx,root[1]+dz,root[2]+yy)),at)
        contour=[(4,-5),(-8,-6),(-21,-13),(-38,-19),(-53,-16),(-65,-9),(-69,0),(-65,9),(-53,16),(-38,19),(-21,13),(-8,6),(4,5)]
        with c.part('tail',at=at,parent='torso',key=('paddle',yaw,p.tail,p.tilt)):
            shape(c,[Q(x,z,2.8) for x,z in contour],'#4d3a34',co.ink,1.3)
            shape(c,[Q(x,z,-2.) for x,z in contour],'#71605a',co.ink,1.15)
            # Diamond scales, confined to the broad central part of the paddle.
            for x in range(-59,-17,8):
                width=14 if x<-27 else 9
                for z in range(-width+3,width-1,6):
                    points=[(x-3,z),(x,z-2.5),(x+3,z),(x,z+2.5)]
                    c.poly([Q(a,b,-2.1) for a,b in points],'#78665d','#4d403c',.65)
            line(c,[Q(-12,-5,-2.2),Q(-28,-11,-2.2),Q(-47,-13,-2.2),Q(-60,-7,-2.2)],'#9b8372',1.)

    def paint_paw(self,c,B,leg,col):
        if leg.kind=='fore':return super().paint_paw(c,B,leg,col)
        # Five webbed hind toes make a broad paddle-shaped foot.
        co=self.a.coat
        shape(c,B([(-7,-7),(0,-8),(6,-5),(14,-3),(16,1),(13,5),(3,7),(-7,4)],
                  [(-9,-6),(-6,-9),(6,-9),(10,-4),(11,3),(8,7),(-8,7),(-11,3)]),col,co.ink,1.15)
        for j in range(5):
            x,y=B([(8+j*1.1,-1+j*1.4)],[(-8+j*4,5)])[0]
            line(c,[(x-2,y-3),(x,y+1)],co.ink,.8)
            c.poly([(x-1,y+1),(x+1,y+1),(x+.5,y+3)],'#bdb199',co.ink,.5)

    def ear_socket(self,s):return (-13.,s*12.,-15.)

    def paint_ear(self,c,co):
        c.oval((0,-3),6.7,7.8,co.base,co.ink,1.2);c.oval((1,-3),3.8,4.5,self.EAR,None)
        line(c,[(-4,-5),(-2,-8),(1,-9)],co.light,.9)

    def paint_head(self,c,B,p,yaw):
        co=self.a.coat
        shape(c,B([(-25,-1),(-21,-15),(-9,-23),(6,-22),(18,-17),(23,-9),(32,-3),(34,5),(27,13),(13,18),(-4,18),(-20,12)],
                  [(-25,-1),(-22,-15),(-12,-23),(0,-24),(12,-23),(22,-15),(26,-4),(27,6),(19,15),(8,19),(-8,19),(-20,14)]),co.base,co.ink,1.65)
        shape(c,B([(-18,-10),(-8,-19),(6,-18),(16,-12),(7,-7),(-9,-6)], [(-19,-10),(-10,-19),(0,-20),(10,-19),(19,-10),(0,-7)]),co.light)
        shape(c,B([(-6,4),(7,0),(19,-2),(30,1),(33,7),(23,15),(9,18),(-7,13)],
                  [(-20,4),(-12,-2),(-5,-1),(5,-1),(12,-2),(20,4),(13,16),(-13,16)]),'#b48b6a')
        self.eyes(c,B,p,yaw,side=(10,-9),front=13.,r=3.7)
        self.snout(c,B,p,yaw,(30,2),(0,3),teeth=True)
        if yaw<40:line(c,[(17,8),(20,11),(24,10)],co.shade,.8)


SQUIRREL_COAT=Coat('#9d8b77','#c7b59a','#776b5d','#837363','#a99883','#423b35')
RACCOON_COAT=Coat('#99938b','#bfb6a8','#77716a','#706b65','#9b9388','#403b39')
BEAVER_COAT=Coat('#906145','#b78b61','#704a39','#75513c','#aa7956','#49332a')
SQUIRREL=Anatomy(44.,-27.,21.,10.,(23.,20.),(18.,17.),(15.,7.,4.),(7.8,5.,3.),5.,Gait(16,.60,7.,'cosine'),Gait(25,.38,12.,'cosine'),SQUIRREL_COAT,(98,126,203,215))
RACCOON=Anatomy(48.,-33.,31.,15.,(23.,21.),(20.,20.),(15.,8.,4.5),(11.,6.2,4.),6.,Gait(18,.66,7.,'cosine'),Gait(26,.49,11.,'cosine'),RACCOON_COAT,(95,117,224,199))
BEAVER=Anatomy(42.,-34.,30.,17.,(21.,19.),(17.,17.),(17.,9.,4.8),(11.,6.,3.8),7.,Gait(13,.72,5.,'cosine'),Gait(21,.55,9.,'cosine'),BEAVER_COAT,(94,114,225,199))
