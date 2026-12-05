"""Stegosaurus: staggered plates and a four-spiked, laterally swinging tail."""
from __future__ import annotations
import math
from ...authoring.rig import add, sub, rotate_point, frame_phase, smooth_track
from ._heavy_quadruped import HeavyArt, Anatomy, Coat, Pose, Gait, shape, line, blend, projection
from ._quadruped_contours import sweep
from ._scorpion_parts import tail_chain
from . import _art_cast_kit as K

TARGET_NAME='stegosaurus'
COAT=Coat('#829563','#a6b77a','#536e51','#637953','#8a996c','#344638')
PLATE='#ba7850'; PLATE_L='#e1ad74'; PLATE_D='#90583c'; HORN='#dfcda1'
ANATOMY=Anatomy(68.,-43.,40.,21.,(38.,32.),(24.,24.),(18.,11.,6.5),(12.,8.,5.8),9.5,
                Gait(22,.78,8,'cosine'),Gait(30,.68,11,'cosine'),COAT,(131,47,294,208))
META=K.enemy_metadata(TARGET_NAME,'Stegosaurus','Quadruped','Large','Heavy','Walk',['animal','dinosaur','stegosaur','quadruped','no_hands'],
    'A Jurassic herbivore with high hips, a tiny low head, staggered rows of tall plates and a four-spiked defensive tail.')
META['tags']=['animal','dinosaur']; META['animation_bindings']['action.melee.primary']={'animation':'attack_side','events':[]}

class StegosaurusArt(HeavyArt):
    SAGITTAL_LEGS=True
    FRAME_SIZE=(432,232); CENTER=216.; GROUND=207.
    BASE_ROWS=[('idle',10,100),('walk',16,85),('notice',8,90),('windup',10,60),('attack_side',32,40),('hit',8,65),('death',14,80),('turnaround',9,65)]
    MIRROR_OF={r+'~mirrored':r for r,_,_ in BASE_ROWS}; ROWS=BASE_ROWS+[(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
    TWEENS=[r for r,_,_ in ROWS if not r.startswith('turnaround')]
    def leg_root_height(self,leg):return -8. if leg.kind=='hind' else 12.

    def pose(self,row,i,n):
        t=frame_phase(i,n,row in ('idle','walk')); a=math.tau*t
        if row=='idle':return Pose(bob=.55*math.sin(a),nod=3*math.sin(a),tail=9*math.sin(a),eye='shut' if i==7 else 'open')
        if row=='walk':return Pose(phase=t,bob=1.1*math.cos(2*a),tilt=1.2*math.sin(2*a),nod=4*math.sin(a),tail=12*math.sin(a-.6))
        if row=='turnaround':return Pose()
        if row=='notice':
            k=math.sin(math.pi*t);return Pose(nod=-18*k,tail=-20*k,eye='wide')
        if row=='windup':return Pose(tilt=1,bob=2,tail=-63+3*math.sin(a),eye='narrow')
        if row=='attack_side':
            tail=smooth_track(t,[(0,-63),(.19,-65),(.47,65),(.63,45),(.84,12),(1,0)])
            return Pose(tail=tail,bob=2*math.sin(math.pi*t),tilt=2*math.sin(a),nod=7*math.sin(a),eye='narrow')
        if row=='hit':
            k=math.sin(math.pi*t);return Pose(dx=-4*k,bob=3*k,tail=-28*k,nod=-15*k,eye='shut')
        if row=='death':
            k=smooth_track(t,[(0,0),(.8,1),(1,1)]);return Pose(bob=34*k,tilt=6*k,nod=15*k,tail=10*k,fold=k,eye='shut',fade=1-max(0,t-.8)/.2)
        raise ValueError(row)

    def draw_tail(self,c,p,yaw):
        root=(-64.,0.,-16.)
        # The chain's local azimuth changes for the defensive lateral sweep.
        # Its lengths stay constant in object space, not screen space.
        at=self.body_point(p,yaw,root); P=projection(yaw)
        bones=tail_chain((0.,0.,0.),(29.,25.,23.,21.,19.),(-166.,-173.,-182.,-188.,-194.))
        theta=math.radians(p.tail)
        def obj(v):
            x,z,y=v;return (root[0]+x*math.cos(theta)-z*math.sin(theta),x*math.sin(theta)+z*math.cos(theta),root[2]+y)
        def Q(v):return sub(self.body_point(p,yaw,obj(v)),at)
        pts=[Q(v) for v in bones]
        with c.part('tail',at=at,parent='torso',key=('tail',yaw,p.tail,p.tilt)):
            c.poly(sweep(pts,(14.,11.,8.,6.,4.2,2.2)),COAT.base,COAT.ink,1.8)
            line(c,[sub(q,(0,3)) for q in pts[1:]],COAT.light,1.2)
            # Two pairs of backward-pointing spikes, attached to the tail
            # in its own rotated lateral plane.
            for j,idx in enumerate((3,4)):
                x,z,y=bones[idx]
                for s in (-1,1):
                    a=Q((x,s*4,y)); b=Q((x-10,s*(18-j*3),y-20+j*3)); d=Q((x-18,s*(25-j*4),y-29+j*5))
                    c.poly([add(a,(-3,2)),add(a,(3,-2)),b,d,add(b,(-3,3))],HORN,COAT.ink,1.0)
                    line(c,[a,b,d],PLATE_D,.8)

    def draw_torso(self,c,p,yaw):
        B=lambda a,b:blend(a,b,yaw); P=projection(yaw)
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            # Far and near rows of plates are separate spatial landmarks;
            # alternating offsets keep the two rows readable in quarter view.
            plates=[(-58,-29,15,18),(-43,-41,18,29),(-25,-49,20,39),(-4,-50,21,42),(18,-45,20,37),(38,-34,16,26),(54,-21,11,16)]
            def plate(x,z,y,w,h):
                verts=[(x-w*.58,y+8),(x-w*.66,y-h*.18),(x-w*.32,y-h*.70),(x+w*.02,y-h),(x+w*.43,y-h*.78),(x+w*.62,y-h*.30),(x+w*.50,y+6)]
                # Plates cant slightly outwards rather than forming parallel
                # paper-thin sagittal sheets at the head-on view.
                cant=math.radians(19 if z>0 else -19)
                thickness=2.6
                def V(a,b,d=0.):
                    return P(x+(a-x)*math.cos(cant)-d*math.sin(cant),z+(a-x)*math.sin(cant)+d*math.cos(cant),b)
                pts=[V(a,b,thickness) for a,b in verts]; other=[V(a,b,-thickness) for a,b in verts]
                shape(c,other,PLATE_D,COAT.ink,1.0)
                for k in range(len(pts)):
                    j=(k+1)%len(pts); c.poly([other[k],other[j],pts[j],pts[k]],PLATE_D,COAT.ink,.55)
                shape(c,pts,PLATE,COAT.ink,1.25)
                line(c,[V(x-w*.34,y-h*.18,thickness),V(x-w*.03,y-h*.54,thickness),V(x+w*.18,y-h*.82,thickness)],PLATE_L,1.45)
                line(c,[V(x+w*.24,y+1,thickness),V(x+w*.35,y-h*.23,thickness),V(x+w*.26,y-h*.53,thickness)],PLATE_D,1.2)
            for j,(x,y,w,h) in enumerate(plates):plate(x+7,-13,y+2,w,h*.90)
            if yaw>=46:
                for x,y,w,h in plates:plate(x,13,y,w,h)
            outline=B([(-76,-5),(-66,-27),(-49,-42),(-27,-48),(-1,-48),(22,-41),(45,-28),(60,-10),(62,10),(46,26),(18,34),(-11,33),(-42,27),(-68,12)],
                      [(-35,-5),(-33,-24),(-26,-42),(-11,-50),(6,-50),(21,-41),(33,-23),(37,-5),(35,15),(27,29),(9,36),(-9,36),(-25,28),(-34,12)])
            shape(c,outline,COAT.base,COAT.ink,1.85)
            shape(c,B([(-69,-10),(-53,-31),(-27,-42),(-1,-41),(24,-31),(45,-17),(30,-13),(6,-24),(-21,-28),(-49,-19)], [(-29,-10),(-22,-32),(-10,-43),(4,-44),(17,-35),(28,-17),(18,-14),(4,-23),(-10,-25),(-21,-19)]),COAT.light)
            shape(c,B([(-62,3),(-38,16),(-10,20),(17,25),(45,18),(58,8),(49,24),(17,33),(-11,29),(-41,23)], [(-29,3),(-20,15),(-8,22),(8,22),(20,14),(29,5),(25,25),(8,34),(-8,34),(-25,24)]),COAT.shade)
            shape(c,B([(-63,8),(-42,14),(-17,18),(8,18),(31,14),(48,8),(49,12),(32,17),(9,21),(-17,20),(-43,15)], [(-27,8),(-18,13),(-7,16),(7,16),(18,13),(27,8),(27,11),(18,16),(7,18),(-7,18),(-18,16)]), '#6d8052')
            if yaw<74:
                for x,y,w,h in plates:plate(x,13,y,w,h)
            for x,y in [(-48,-12),(-30,-22),(-15,-8),(3,-22),(19,-10),(35,-5),(-29,9),(8,12)]:
                cx=x*math.cos(math.radians(yaw));c.oval((cx,y),3.8,2.3,COAT.shade,None,angle=-18);c.line([(cx-2,y-1),(cx,y-2),(cx+2,y-1)],COAT.light,.7)

    def draw_foot(self,c,name,at,angle,yaw,leg,near):
        col=COAT.base if near else COAT.far
        with c.part(name+'_foot',at=at,degrees=angle,parent=name+'_lower',key=('foot',yaw,leg.kind,near)):
            B=lambda a,b:blend(a,b,yaw)
            shape(c,B([(-8,-8),(1,-9),(6,-5),(11,0),(11,4),(3,6),(-7,4)], [(-8,-8),(0,-10),(8,-8),(9,0),(8,5),(0,6),(-8,5)]),col,COAT.ink,1.25)
            for j in range(3):
                x,y=B([(6+j*1.9,1+j*1.5)],[((j-1)*5.4,4)])[0];c.oval((x,y),2.7,1.8,HORN,COAT.ink,.7)

    def draw_head(self,c,p,yaw):
        B=lambda a,b:blend(a,b,yaw);at=self.body_point(p,yaw,(70,0,8));angle=p.nod+p.tilt
        with c.part('head',at=at,degrees=angle,parent='torso',key=('head',yaw,p.eye)):
            shape(c,B([(-25,-14),(-11,-20),(4,-18),(13,-11),(27,-8),(34,-1),(33,8),(24,14),(8,18),(-7,17),(-21,12),(-27,4)], [(-13,-14),(-7,-18),(0,-20),(8,-18),(14,-11),(17,-2),(15,8),(8,14),(0,16),(-8,14),(-14,8),(-16,-3)]),COAT.base,COAT.ink,1.5)
            shape(c,B([(-19,-11),(-9,-16),(4,-14),(11,-8),(4,-3),(-8,-4)], [(-9,-10),(-4,-15),(0,-17),(6,-15),(10,-10),(0,-5)]),COAT.light)
            shape(c,B([(18,-7),(28,-6),(34,-1),(32,8),(24,11),(18,11),(13,4)], [(-9,0),(-4,-3),(4,-3),(9,0),(8,9),(0,11),(-8,9)]),HORN,COAT.ink,1.)
            for s in ((1,) if yaw<35 else (-1,1)):
                x,y=B([(8,-7)],[(-s*7.5,-7)])[0]
                if p.eye=='shut':line(c,[(x-3,y),(x,y+1),(x+3,y)],COAT.ink,1.3)
                else:c.oval((x,y),3.2,2.8,'#cbb352',COAT.ink,.95);c.disk((x+.5,y),1.7,COAT.ink,None);c.disk((x-.5,y-.8),.6,'#fff0ce',None)
            nx,ny=B([(28,-1)],[(0,2)])[0];c.oval((nx,ny),1.7,1.2,COAT.ink,None)
            line(c,B([(13,10),(23,12),(30,9)], [(-6,9),(0,10),(6,9)]),COAT.ink,1.0)
            line(c,B([(-10,-10),(-2,-8),(6,-9)], [(-9,-10),(0,-12),(9,-10)]),COAT.shade,.8)

ART=StegosaurusArt(TARGET_NAME,ANATOMY,META)
ACTOR_METADATA=ART.ACTOR_METADATA
render=ART.render
_render_frame=ART.render_frame
ROWS=ART.ROWS
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
