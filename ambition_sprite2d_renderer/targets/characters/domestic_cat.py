"""Natural domestic short-haired tabby on the existing quadruped part rig."""
from __future__ import annotations
import math
from ...authoring.rig import add, sub, rotate_point, frame_phase, smooth_track, lerp_point
from ._heavy_quadruped import HeavyArt, Anatomy, Coat, Pose, Gait, shape, line, blend, projection
from ._quadruped_contours import sweep
from ._scorpion_parts import tail_chain
from ...rigbuild.quadruped import GALLOP_PHASES, WALK_PHASES
from . import _art_cast_kit as K

TARGET_NAME='domestic_cat'
COAT=Coat('#b88657','#e0b280','#95603f','#927050','#bc9670','#44332a')
CREAM='#f0d7b0'; STRIPE='#704a35'; PINK='#c58782'
ANATOMY=Anatomy(62.,-35.,33.,12.,(27.,25.),(24.,25.),(13.,7.5,4.),(9.,5.5,3.8),6.6,
                Gait(20,.66,9,'smoothstep_sine'),Gait(30,.45,16,'smoothstep_sine'),COAT,(76,73,182,177))
META=K.enemy_metadata(TARGET_NAME,'Domestic Cat','Quadruped','Standard','Light','Walk',['animal','cat','felid','quadruped','no_hands'],
                     'A domestic short-haired mackerel tabby with a white chin, amber eyes, a light step and a flexible ringed tail.')
META['tags']=['animal','felid']; META['animation_bindings'].update({'locomotion.run':{'animation':'run','events':[]}})


class CatArt(HeavyArt):
    SAGITTAL_LEGS=True
    BASE_ROWS=[('idle',12,100),('walk',16,70),('run',16,45),('notice',8,75),('windup',8,50),('attack_side',16,35),('hit',6,55),('death',12,70),('turnaround',9,65),('groom',16,95)]
    MIRROR_OF={r+'~mirrored':r for r,_,_ in BASE_ROWS}
    ROWS=BASE_ROWS+[(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
    TWEENS=[r for r,_,_ in ROWS if not r.startswith('turnaround')]

    def gait_phase(self,p,leg):
        phases=GALLOP_PHASES if p.charge else WALK_PHASES
        return phases[('near_' if leg.side==1 else 'far_')+leg.kind]

    def paw_offset(self,p,leg):
        if p.eye=='shut':  # grooming, rather than a defensive swipe
            return 22*p.paw,36*p.paw
        return 19*p.paw,15*p.paw

    def pose(self,row,i,n):
        t=frame_phase(i,n,row in ('idle','walk','run','groom')); w=math.tau*t
        if row=='idle':return Pose(bob=.65*math.sin(w),nod=2*math.sin(w),ear=5*math.sin(w*2),tail=7*math.sin(w),eye='shut' if i in (8,9) else 'open')
        if row in ('walk','run'):
            run=row=='run';return Pose(phase=t,charge=run,bob=(2 if run else 0)+(-2 if run else -1)*math.cos(2*w),tilt=(4 if run else 1.2)*math.sin(w),nod=3*math.sin(w),tail=12*math.sin(w-.8))
        if row=='turnaround':return Pose()
        if row=='notice':
            k=math.sin(math.pi*t);return Pose(nod=-13*k,ear=-12*k,tail=22*k,eye='wide')
        if row=='windup':return Pose(bob=8,tilt=5,nod=8,tail=-18+4*math.sin(w),eye='narrow')
        if row=='attack_side':
            k=math.sin(math.pi*t);return Pose(bob=1*k,tilt=-5*k,dx=5*k,nod=8*k,paw=k,tail=-25*k,eye='narrow')
        if row=='hit':
            k=math.sin(math.pi*t);return Pose(bob=3*k,dx=-5*k,tilt=5*k,ear=28*k,tail=30*k,eye='shut')
        if row=='death':
            k=smooth_track(t,[(0,0),(.7,1),(1,1)]);return Pose(bob=29*k,tilt=3*k,nod=18*k,tail=-45*k,fold=k,eye='shut',fade=1-max(0,t-.8)/.2)
        if row=='groom':
            k=.65+.35*math.sin(w);return Pose(bob=7,nod=39*k,paw=k,eye='shut',tail=4*math.sin(w))
        raise ValueError(row)

    def draw_tail(self,c,p,yaw):
        # Fixed-length chain in the sagittal plane; use the shared soft
        # contour sweeper to avoid ring seams at each vertebra.
        points=tail_chain((-42.,0.,-12.),(17.,18.,16.,14.,12.),
                          (-150+p.tail*.35,-124+p.tail*.5,-94+p.tail*.7,-65+p.tail*.9,-31+p.tail))
        at=self.body_point(p,yaw,points[0]); pts=[sub(self.body_point(p,yaw,v),at) for v in points]
        # At the front, let the tail curl to one side of the torso.
        si=math.sin(math.radians(yaw))
        pts=[(x-14*si*(i/5)**2,y) for i,(x,y) in enumerate(pts)]
        with c.part('tail',at=at,parent='torso',key=('tail',yaw,round(p.tail,4),p.tilt)):
            widths=(6.3,5.5,4.7,4.1,3.5,2.3)
            contour=sweep(pts,widths); c.poly(contour,COAT.base,COAT.ink,1.4)
            for i in range(1,len(pts)-1):
                a,b=pts[i-1],pts[i];d=math.dist(a,b)
                if d<1:continue
                nx,ny=(-(b[1]-a[1])/d,(b[0]-a[0])/d)
                for f in (.32,.75):
                    x,y=lerp_point(a,b,f);r=widths[i]*.78
                    c.line([(x-nx*r,y-ny*r),(x+nx*r,y+ny*r)],STRIPE,2.4)
            c.disk(pts[-1],2.4,STRIPE,None)

    def draw_torso(self,c,p,yaw):
        B=lambda a,b:blend(a,b,yaw)
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            outline=B([(-50,-3),(-46,-18),(-29,-23),(-10,-20),(13,-21),(31,-25),(45,-17),(46,1),(39,15),(25,23),(4,18),(-17,9),(-35,19),(-47,14)],
                      [(-22,-3),(-20,-17),(-13,-23),(-5,-24),(5,-24),(14,-22),(21,-15),(23,1),(20,15),(12,23),(3,25),(-7,25),(-17,19),(-21,13)])
            shape(c,outline,COAT.base,COAT.ink,1.6)
            shape(c,B([(-44,-11),(-30,-19),(-12,-16),(12,-16),(31,-20),(40,-14),(28,-10),(5,-8),(-19,-9),(-37,-4)],
                      [(-19,-10),(-13,-18),(-4,-20),(7,-19),(15,-16),(19,-9),(10,-6),(0,-5),(-10,-7),(-17,-4)]),COAT.light)
            shape(c,B([(-40,8),(-20,3),(-2,12),(19,15),(37,8),(39,15),(24,22),(4,17),(-17,8),(-34,17)],
                      [(-19,8),(-11,4),(0,7),(10,4),(19,8),(19,14),(11,22),(0,24),(-11,22),(-19,15)]),CREAM)
            co=math.cos(math.radians(yaw))
            for x,y,reach in [(-37,-16,21),(-25,-19,16),(-12,-17,14),(1,-18,20),(15,-19,22),(29,-21,22)]:
                X=x*co; Y=y
                if yaw>62:continue
                shape(c,[(X-2,Y),(X+3,Y),(X+5,Y+reach*.38),(X+2,Y+reach),(X-1,Y+reach*.62),(X,Y+reach*.30)],STRIPE)
            line(c,B([(-45,-9),(-29,-19),(-8,-16),(13,-17),(31,-21)], [(-19,-9),(-11,-18),(0,-20),(11,-18),(19,-9)]),STRIPE,2.)

    def draw_foot(self,c,name,at,angle,yaw,leg,near):
        col=COAT.base if near else COAT.far
        with c.part(name+'_foot',at=at,degrees=angle,parent=name+'_lower',key=('paw',yaw,leg.kind,near)):
            B=lambda a,b:blend(a,b,yaw)
            shape(c,B([(-5,-6),(0,-8),(4,-5),(8,-2),(10,2),(7,5),(1,6),(-5,4)],
                      [(-6,-5),(-4,-8),(0,-8),(4,-8),(6,-4),(6,3),(0,6),(-6,3)]),col,COAT.ink,1.15)
            for x in (2,5):
                line(c,B([(x+2,0),(x+2,4)],[(x-4,1),(x-4,5)]),STRIPE,.8)

    def draw_head(self,c,p,yaw):
        B=lambda a,b:blend(a,b,yaw); P=projection(yaw)
        groom=p.paw if p.eye=='shut' else 0.
        at=self.body_point(p,yaw,(42,0,-18+12*groom)); angle=p.nod+p.tilt
        def loc(q):return add(at,rotate_point(q,angle))
        for s in (-1,1):
            # Keep the ears narrower and more upright so the front and three-quarter
            # views read as a domestic cat rather than a fox-like silhouette.
            root=P(-7,s*9.5,-15.5)
            with c.part(f'ear_{s:+d}',at=loc(root),degrees=angle+s*(4+p.ear*.75),parent='head',key=('ear',yaw,s)):
                shape(c,[(-6,4),(-7,-2),(-5,-14),(-1,-20),(3,-15),(7,-4),(6,5)],COAT.base,COAT.ink,1.4)
                shape(c,[(-3,1),(-4,-5),(-1,-13),(3,-6),(3,1)],PINK)
                line(c,[(-4,-2),(-3,-9),(-1,-16)],COAT.light,1.0)
        with c.part('head',at=at,degrees=angle,parent='torso',key=('head',yaw,p.eye)):
            outline=B([(-24,0),(-21,-13),(-11,-21),(4,-21),(14,-15),(18,-8),(25,-2),(27,4),(21,10),(12,17),(1,18),(-12,14),(-21,9)],
                      [(-23,0),(-21,-13),(-12,-21),(0,-23),(12,-21),(21,-13),(24,-3),(24,5),(18,12),(10,17),(0,20),(-10,17),(-20,10)])
            shape(c,outline,COAT.base,COAT.ink,1.6)
            shape(c,B([(-18,-9),(-10,-18),(4,-18),(12,-12),(4,-8),(-7,-6)], [(-17,-10),(-10,-18),(0,-20),(10,-18),(17,-10),(0,-8)]),COAT.light)
            shape(c,B([(-7,6),(6,2),(17,0),(25,5),(20,12),(12,17),(2,17),(-9,12)], [(-17,5),(-9,1),(0,4),(9,1),(17,5),(13,14),(0,19),(-13,14)]),CREAM)
            for k in (-1,1):
                if k<0 and yaw<35:continue
                x,y=B([(8,-6)], [(-k*12,-7)])[0]
                if k<0:x=lerp_point((20,-5),(-k*12,-7),math.sin(math.radians(yaw)))[0]
                if p.eye=='shut':line(c,[(x-5,y),(x,y+1),(x+5,y)],COAT.ink,1.4)
                else:
                    c.oval((x,y),5.5,3.9 if p.eye!='wide' else 5.0,'#c4a44b',COAT.ink,1.2)
                    c.oval((x+.6,y),1.35,3.1,'#272724',None)
                    c.disk((x-.9,y-1.5),.85,'#fff3d7',None)
                line(c,[(x-5,y-5),(x,y-7),(x+4,y-5)],STRIPE,1.55)
            nx,ny=B([(24,1)],[(0,3)])[0]
            c.poly([(nx-3,ny-1),(nx+3,ny-1),(nx,ny+3)],'#9d635e',COAT.ink,.8)
            line(c,[(nx,ny+3),(nx-1,ny+6),(nx-6,ny+8)],COAT.ink,1.)
            if yaw>45:line(c,[(nx,ny+6),(nx+6,ny+8)],COAT.ink,1.)
            for s in ((1,) if yaw<40 else (-1,1)):
                x,y=B([(17,8)],[(s*10,8)])[0]; sign=1 if yaw<40 else s
                for j in range(3):
                    c.disk((x-sign*(j%2)*2,y+j*1.5),.65,STRIPE,None)
                    line(c,[(x,y+j*1.5),(x+sign*10,y-3+j*4),(x+sign*15,y-4+j*5)],'#e9d9bd',.8)
            line(c,B([(-7,-19),(-2,-13),(4,-9)], [(-8,-19),(0,-12),(8,-19)]),STRIPE,1.7)
            line(c,B([(-17,-10),(-13,-4),(-16,3)], [(-17,-10),(-19,-5),(-18,0)]),STRIPE,2.)

ART=CatArt(TARGET_NAME,ANATOMY,META)
ACTOR_METADATA=ART.ACTOR_METADATA
render=ART.render
_render_frame=ART.render_frame
ROWS=ART.ROWS
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
