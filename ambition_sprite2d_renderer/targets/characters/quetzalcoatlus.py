"""Azhdarchid pterosaur with a weight-bearing wrist and single long wing digit.

Grounded motion uses the shared quadruped contact solver. The membrane
uses the same curved-edge primitive as the bat wing, but is not a bat's
multi-digit fan. The neck and wing digit retain fixed axial lengths.
"""
from dataclasses import dataclass
import math
from ...authoring.rig import add, sub, rotate_point as rot, frame_phase, smooth_track, smoothstep, lerp_point
from ...authoring.surface_gait import Gait
from ...authoring.skeleton import two_bone_ik_points
from ._heavy_quadruped import HeavyArt, Anatomy, Coat, Pose, LegPose, blend, projection, shape, line, tint
from ._quadruped_contours import articulated, sweep
from ._bat_wing import scallop
from ._rat_parts import limb_segment
from ._small_mammals import rows
from . import _art_cast_kit as K

TARGET_NAME='quetzalcoatlus'
COAT=Coat('#756457','#a28b74','#504740','#594d45','#897466','#39322e')
MEM='#b49174'; MEM_D='#846c60'; MEM_L='#d4b99a'; BEAK='#cba071'; CREST='#a25945'; BELLY='#e3caa3'
ANATOMY=Anatomy(122.,-39.,36.,17.,(56.,58.),(59.,60.),(15.,8.,5.),(13.,7.,5.),8.,
    Gait(27.,.74,10.,'cosine'),Gait(38.,.58,15.,'cosine'),COAT,(240,78,438,426))
META=K.enemy_metadata(TARGET_NAME,'Quetzalcoatlus','Quadruped','Large','Heavy','Walk',
    ['animal','pterosaur','winged','no_hands'],'A tall azhdarchid pterosaur with a long stiff neck, pointed bill, weight-bearing wrists and membranous wings.')
META['tags']=['animal','pterosaur','prehistoric']; META['actions']={'default_preset':'peaceful'}
for key in ('run','takeoff','fly','glide','land'):
    META['animation_bindings']['locomotion.'+key]={'animation':key,'events':[]}
META['animation_bindings']['action.melee.primary']={'animation':'attack_side','events':[]}

@dataclass(frozen=True)
class PterosaurPose(Pose):
    flight: float=0.
    stroke: float=0.
    neck: float=0.

class QuetzalcoatlusArt(HeavyArt):
    SAGITTAL_LEGS=True
    FRAME_SIZE=(720,480); CENTER=360.;GROUND=426.
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('takeoff',18,60),('fly',20,65),('glide',12,100),('land',18,65)])
    FINGER_LENGTHS=(51.,42.,30.)
    NECK_LENGTHS=(40.,37.,34.)

    def leg_root_height(self,leg):return -3. if leg.kind=='fore' else 3.

    def pose(self,row,i,n):
        t=frame_phase(i,n,row in ('idle','walk','run','fly','glide'));a=math.tau*t
        if row=='idle':return PterosaurPose(bob=math.sin(a),nod=2*math.sin(a),neck=2*math.sin(a),eye='shut' if i==9 else 'open')
        if row in ('walk','run'):
            k=1. if row=='walk' else 1.5
            return PterosaurPose(phase=t,charge=row=='run',bob=k*1.5*math.cos(2*a),tilt=2*k*math.sin(a),neck=11+3*math.sin(a),nod=4*math.sin(a))
        if row=='turnaround':return PterosaurPose()
        if row=='notice':
            k=math.sin(math.pi*t);return PterosaurPose(neck=-9*k,nod=-8*k,eye='wide')
        if row=='windup':return PterosaurPose(bob=4,tilt=3,neck=-14,nod=-8,eye='narrow')
        if row=='attack_side':
            k=smooth_track(t,[(0,0),(.25,0),(.45,1),(.58,1),(.9,0),(1,0)])
            return PterosaurPose(dx=4*k,bob=2*k,tilt=4*k,neck=40*k,nod=14*k,gape=.6*k,eye='narrow')
        if row=='hit':
            k=math.sin(math.pi*t);return PterosaurPose(dx=-4*k,bob=3*k,neck=-12*k,eye='shut')
        if row=='death':
            k=smooth_track(t,[(0,0),(.8,1),(1,1)]);return PterosaurPose(bob=55*k,tilt=5*k,fold=k,neck=59*k,nod=18*k,eye='shut',fade=1-max(0,t-.8)/.2)
        if row in ('takeoff','fly','glide','land'):
            f=1. if row in ('fly','glide') else smoothstep(t) if row=='takeoff' else 1-smoothstep(t)
            stroke=math.sin(a) if row!='glide' else .12*math.sin(a)
            return PterosaurPose(flight=f,stroke=stroke,bob=-60*f+3*f*math.cos(a),tilt=5*f,neck=55*f,nod=-9*f)
        raise ValueError(row)

    def leg_pose(self,p,leg,yaw):
        g=super().leg_pose(p,leg,yaw)
        if not p.flight:return g
        # Ground goals are blended in local sagittal space, not after solving.
        # A pterosaur has the same arm/wrist in flight as it does on the floor.
        P=projection(yaw);root=add((p.dx,p.bob),rot((leg.x,self.leg_root_height(leg)),p.tilt))
        ground=(leg.x+(3 if leg.kind=='fore' else -2),self.a.height-6)
        if leg.kind=='fore':
            # Both wings sweep rearward in the side projection. The far
            # wing has a shallower projected stroke instead of crossing the neck.
            dx=(-70. if leg.side==1 else -65.);dy=(-27.+46*p.stroke if leg.side==1 else -50.+32*p.stroke)
            airborne=add(root,(dx,dy));bend=-1. if leg.side==1 else 1.
        else:
            airborne=add(root,(-25.,52.));bend=1.
        # Keep a consistent bend branch through launch and landing.
        if leg.kind=='fore':bend=-1.
        target=lerp_point(ground,airborne,p.flight);pitch=-26*p.flight
        j,a,f=articulated(root,target,leg.lengths,(2.8,7.),bend,pitch)
        Q=lambda q:add(self.rest_origin(yaw),P(q[0],leg.z,q[1]))
        return LegPose(Q(root),Q(j),Q(a),Q(f),Q(target),pitch*math.cos(math.radians(yaw)))

    def finger_chain(self,p,leg,yaw,g):
        """Single fourth digit; three fixed phalanges plus the short free fingers."""
        P=projection(yaw);ground=(-132.,-111.,-90.)
        # In the folded pose the finger rests up the trailing side of the
        # forearm. In flight it fans rearward with the wrist stroke.
        flight=(164.-46*p.stroke,176.-32*p.stroke,183.-21*p.stroke) if leg.side==1 else (207.-32*p.stroke,198.-25*p.stroke,188.-16*p.stroke)
        pts=[g.ankle]
        for length,a,b in zip(self.FINGER_LENGTHS,ground,flight,strict=True):
            angle=math.radians(a+((b-a+180)%360-180)*p.flight)
            # Folded finger lies in the body sagittal plane. It remains a
            # single chain; no artificial fan of independent membrane ribs.
            x=length*math.cos(angle);y=length*math.sin(angle)
            pts.append(add(pts[-1],P(x,0,y)))
        return pts

    def draw_leg(self,c,p,leg,yaw):
        if leg.kind=='hind':return super().draw_leg(c,p,leg,yaw)
        g=self.leg_pose(p,leg,yaw);name=leg.name;near=leg.side==1 or yaw>72
        col=COAT.base if near else COAT.far;light=COAT.light if near else COAT.far_light
        membrane=MEM if near else MEM_D
        chain=self.finger_chain(p,leg,yaw,g)
        hip=next(l for l in self.legs() if l.kind=='hind' and l.side==leg.side)
        # The trailing membrane anchors to the actual ipsilateral hind ankle.
        # In the folded pose its visible area collapses toward the flank.
        hind=self.leg_pose(p,hip,yaw).ankle
        flank=self.body_point(p,yaw,(-23.,leg.z,5.))
        # In stance the free membrane is gathered along the upper arm.
        # Its lower edge is a narrow fold, not a taut sail to the hip.
        gathered=lerp_point(g.knee,flank,.76)
        anchor=lerp_point(gathered,hind,p.flight)
        edge=scallop(chain[-1],anchor,g.ankle,.12+.23*(1-p.flight))
        outline=[g.root,g.knee,g.ankle,*chain[1:],*edge[1:],flank]
        # Center the local raster on the membrane bounds to fit the same
        # part canvas at both extremes of the wing stroke.
        at=tuple((min(q[j] for q in outline)+max(q[j] for q in outline))*.5 for j in (0,1))
        Q=lambda q:sub(q,at)
        with c.part(name+'_membrane',at=at,parent='torso',key=('membrane',near,yaw,tuple(Q(q) for q in outline))):
            # Separate contiguous panels avoid self-crossing fills when the
            # finger folds back across the elbow. Only the free boundary
            # receives a contour; shared panel edges remain uninked.
            # Fill adjacent membrane panels along the articulated chain.
            # Each panel is simple even when the projected wing folds over
            # itself. Keep the curved free boundary at the distal tip.
            for u,v in ((g.root,g.knee),(g.knee,g.ankle),*zip(chain[:-2],chain[1:-1])):
                c.poly([Q(q) for q in (u,v,anchor)],membrane,None)
            c.poly([Q(q) for q in (g.root,anchor,flank)],membrane,None)
            c.poly([Q(q) for q in (chain[-2],chain[-1],*edge[1:])],membrane,None)
            line(c,[Q(q) for q in edge],COAT.shade,1.15)
            # Use broad translucent-looking values inside each panel.
            # The color changes follow the finger rather than drawing
            # hard bands across the wrist or elbow.
            finger=chain
            for u,v in zip(finger[:-2],finger[1:-1]):
                for f,amount in ((.20,.17),(.34,.11)):
                    strip=[lerp_point(q,anchor,k) for q,k in ((u,f),(v,f),(v,f+.12),(u,f+.12))]
                    c.poly([Q(q) for q in strip],tint(membrane,MEM_L,amount),None)
            shadow=[lerp_point(q,anchor,.15) for q in (g.root,g.knee,g.ankle)]
            c.poly([Q(q) for q in (g.root,g.knee,g.ankle,*shadow[::-1])],tint(membrane,MEM_D,.42),None)
            if p.flight>.55:
                line(c,[Q(q) for q in (anchor,flank,g.root)],COAT.shade,.85)
                for f in (.38,.67):
                    line(c,[Q(lerp_point(q,anchor,f)) for q in chain[:-1]],tint(membrane,MEM_L,.38),.9)
            else:
                line(c,[Q(lerp_point(q,anchor,.25)) for q in finger],tint(membrane,MEM_D,.70),1.0)
        self.draw_foot(c,name,g.foot,g.angle,yaw,leg,near)
        limb_segment(c,name+'_lower',g.knee,g.ankle,6.4,4.7,col,light,COAT.shade,parent=name+'_upper')
        limb_segment(c,name+'_upper',g.root,g.knee,13.,6.4,col,light,COAT.shade,parent='torso',extension=5.)
        # The finger is continuous skin over the three fixed-length joints.
        with c.part(name+'_digit',at=g.ankle,parent=name+'_lower',key=('digit',near,yaw,tuple(sub(q,g.ankle) for q in chain))):
            pts=[sub(q,g.ankle) for q in chain]
            outline=sweep(pts,(3.8,2.9,1.9,.8))
            c.poly(outline,col,None)
            c.line(outline[2:-2],COAT.shade,.95)
            line(c,[add(q,(0,-1)) for q in pts],light,.8)

    def draw_foot(self,c,name,at,angle,yaw,leg,near):
        B=lambda a,b:blend(a,b,yaw);col=COAT.base if near else COAT.far
        with c.part(name+'_foot',at=at,degrees=angle,parent=name+'_lower',key=('foot',yaw,leg.kind,near)):
            shape(c,B([(-6,-7),(1,-8),(6,-4),(10,1),(9,4),(1,5),(-6,2)],
                      [(-7,-6),(0,-8),(7,-6),(8,1),(6,5),(0,6),(-7,4)]),col,COAT.ink,1.1)
            for j in range(3):
                x,y=B([(5+j*2,1+j*1.1)],[((j-1)*5,3)])[0]
                shape(c,[(x-2,y-2),(x+2,y-3),(x+5,y),(x+1,y+3)],'#d2bfa2',COAT.ink,.65)

    def draw_torso(self,c,p,yaw):
        B=lambda a,b:blend(a,b,yaw)
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            shape(c,B([(-44,-5),(-42,-24),(-27,-36),(-5,-37),(16,-33),(37,-27),(48,-12),(46,10),(31,25),(8,31),(-15,26),(-33,17),(-43,7)],
                      [(-23,-5),(-22,-24),(-13,-36),(0,-39),(13,-36),(23,-26),(29,-12),(28,11),(21,25),(6,32),(-9,29),(-23,17),(-28,7)]),COAT.base,COAT.ink,1.6)
            shape(c,B([(-37,-17),(-23,-30),(-5,-31),(17,-27),(34,-19),(36,-10),(9,-8),(-18,-12)],
                      [(-19,-17),(-11,-30),(0,-33),(11,-30),(20,-21),(23,-10),(9,-8),(-11,-12)]),COAT.light)
            shape(c,B([(-24,11),(-2,13),(22,5),(40,-7),(43,8),(28,24),(8,29),(-16,24)],
                      [(-22,9),(-9,13),(9,13),(22,9),(24,16),(17,26),(0,30),(-18,24)]),BELLY)
            for x,y in [(-26,-12),(-12,-18),(6,-18),(23,-9),(-18,5),(8,5)]:
                x*=math.cos(math.radians(yaw));line(c,[(x-4,y-2),(x,y+2),(x+3,y+3)],COAT.shade,.8)

    def neck_points(self,p,yaw):
        # Azhdarchid neck is relatively stiff. Most motion comes from the
        # root and head, not a snake-like, tightly folded S bend.
        origin=(25.,0.,-21.); pts=[origin]
        for length,a in zip(self.NECK_LENGTHS,(-71.,-79.,-74.),strict=True):
            th=math.radians(a+p.neck);x,z,y=pts[-1];pts.append((x+length*math.cos(th),z,y+length*math.sin(th)))
        return [self.body_point(p,yaw,q) for q in pts]

    def draw_head(self,c,p,yaw):
        B=lambda a,b:blend(a,b,yaw);pts=self.neck_points(p,yaw);at=pts[0];Q=lambda q:sub(q,at)
        with c.part('neck',at=at,parent='torso',key=('neck',yaw,p.neck,p.tilt)):
            outline=sweep([Q(q) for q in pts],(16.,11.,8.,9.));n=len(outline)//2
            a,b=outline[:n],outline[n:][::-1]
            c.poly(outline,COAT.base,None)
            c.poly([lerp_point(x,y,.54) for x,y in zip(a,b)]+b[::-1],BELLY,None)
            # Keep the junction open at the shoulder, and use one outer contour.
            c.line(a[8:-2],COAT.ink,1.3);c.line(b[8:-2],COAT.ink,1.3)
            line(c,[lerp_point(x,y,.23) for x,y in zip(a[4:-3],b[4:-3])],COAT.light,1.)
        at=pts[-1];angle=p.tilt+p.nod
        jaw=B([(5,1)],[(0,5)])[0]
        with c.part('jaw',at=add(at,rot(jaw,angle)),degrees=angle+p.gape*18*math.cos(math.radians(yaw)),parent='head',key=('jaw',yaw,p.gape)):
            c.poly(B([(-5,0),(26,3),(67,9),(105,13),(66,14),(21,10),(-5,6)],
                     [(-11,0),(-7,3),(-3,10),(0,17),(3,10),(7,3),(11,0)]),BEAK,COAT.ink,1.1)
        with c.part('head',at=at,degrees=angle,parent='torso',key=('head',yaw,p.eye)):
            # Narrow bony crest, not a broad Pteranodon crest.
            shape(c,B([(-19,-7),(-24,-26),(-18,-37),(-2,-33),(14,-22),(18,-12),(1,-8)],
                      [(-8,-8),(-8,-27),(-4,-36),(3,-35),(8,-25),(10,-12),(0,-8)]),CREST,COAT.ink,1.2)
            shape(c,B([(-16,-3),(-15,-16),(-4,-23),(12,-19),(23,-9),(35,-3),(28,6),(9,12),(-9,11)],
                      [(-15,-3),(-13,-15),(-5,-23),(5,-23),(13,-15),(15,-5),(12,7),(0,12),(-12,7)]),COAT.base,COAT.ink,1.4)
            c.poly(B([(14,-12),(37,-5),(69,3),(111,14),(65,10),(31,5),(13,5)],
                     [(-12,-9),(-8,-6),(-4,8),(0,20),(4,8),(8,-6),(12,-9)]),BEAK,COAT.ink,1.3)
            line(c,B([(23,-7),(58,2),(94,10)],[(0,-7),(0,7),(0,16)]),MEM_L,1.25)
            for s in ((1,) if yaw<35 else (-1,1)):
                x,y=B([(7,-11)],[(s*10,-10)])[0]
                if p.eye=='shut':line(c,[(x-3,y),(x,y+1),(x+3,y)],COAT.ink,1.2)
                else:c.disk((x,y),3.4,'#dcb36e',COAT.ink,.8);c.disk((x+.6,y),1.8,COAT.ink,None);c.disk((x-.7,y-1),.6,'#fff2d7',None)
            x,y=B([(25,-6)],[(0,-3)])[0];c.oval((x,y),1.6,.8,COAT.ink,None)

    def draw_tail(self,c,p,yaw):
        at=self.body_point(p,yaw,(-39.,0.,1.));B=lambda a,b:blend(a,b,yaw)
        with c.part('tail',at=at,degrees=p.tilt,parent='torso',key=('tail',yaw)):
            shape(c,B([(5,-5),(-10,-4),(-20,3),(-8,7),(5,5)],[(5,-5),(0,-5),(-5,3),(0,8),(5,5)]),COAT.base,COAT.ink,1.1)

ART=QuetzalcoatlusArt(TARGET_NAME,ANATOMY,META)
ART.TRACK_PARENTS['neck']='torso'
for side in (-1,1):
    name=f'fore_{side:+d}';ART.TRACK_PARENTS[name+'_membrane']='torso';ART.TRACK_PARENTS[name+'_digit']=name+'_lower'
ACTOR_METADATA=ART.ACTOR_METADATA
FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
