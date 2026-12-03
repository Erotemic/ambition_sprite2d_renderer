"""Giant ground sloth with weight-bearing curved claws and a browsing rear."""
from dataclasses import replace
import math
from ...authoring.rig import add, rotate_point as rot, frame_phase, smooth_track, lerp_point
from ...authoring.surface_gait import Gait
from ._heavy_quadruped import Anatomy, Coat, LegPose, blend, projection, shape, line, tint
from ._rat_parts import limb_segment
from ._small_mammals import SmallMammalArt, MammalPose, rows
from ._woodland_carnivores import WoodlandArt, wildlife_metadata
from ._quadruped_contours import articulated
from ._scorpion_parts import tail_chain
from ._prehistoric_fur import fur_outline

TARGET_NAME='megatherium'
COAT=Coat('#987153','#bc9976','#71513e','#775744','#a17e61','#46362e')
ANATOMY=Anatomy(94.,-45.,41.,24.,(47.,44.),(48.,45.),(28.,15.,10.),(24.,14.,9.),12.,
    Gait(24.,.79,8.,'cosine'),Gait(30.,.67,11.,'cosine'),COAT,(147,111,330,322))
META=wildlife_metadata(TARGET_NAME,'Megatherium',['ice_age','ground_sloth','prehistoric'],
    'A giant ground sloth with a massive pelvis, shaggy coat, muscular tail and long curved foreclaws.',('browse','rear'))
META['body'].update(body_kind='Large',mass_class='Heavy')

class MegatheriumArt(WoodlandArt):
    FRAME_SIZE=(470,360); CENTER=235.; GROUND=324.
    HEAD_AT=(66.,0.,-32.); REAR_PITCH=57.
    BODY_SIDE=((-78,-4),(-73,-32),(-53,-51),(-26,-48),(7,-46),(36,-37),(61,-24),(70,1),(48,34),(16,39),(-20,39),(-57,37),(-73,22))
    BODY_FRONT=((-35,-4),(-34,-29),(-21,-50),(-5,-53),(15,-51),(31,-40),(39,-24),(42,5),(30,35),(10,44),(-12,43),(-32,34),(-39,19))
    HEAD_SIDE=((-29,1),(-28,-13),(-19,-21),(-6,-23),(11,-22),(23,-16),(35,-10),(39,-1),(37,10),(22,16),(5,19),(-18,14))
    HEAD_FRONT=((-24,1),(-23,-15),(-15,-24),(0,-28),(15,-24),(23,-15),(28,-7),(28,2),(22,14),(8,21),(-9,21),(-23,14))
    TAIL_ROOT=(-65.,0.,12.); TAIL_LENGTHS=(22.,23.,21.,12.); TAIL_ANGLES=(157,147,148,153); TAIL_WIDTHS=(16.,13.,9.,5.,1.)
    EAR_OUTLINE=((-7,3),(-8,-5),(-4,-11),(3,-12),(8,-7),(8,1),(4,5))
    EAR_INNER=((-4,0),(-5,-5),(-1,-8),(4,-7),(5,-2),(2,2))
    BELLY='#806049'; PAW='#5e493b'; EAR='#946f61'; BRUSH=True
    NOSE_SIDE=(36.,-1.); NOSE_FRONT=(0.,4.); EYE_SIDE=(9.,-10.); EYE_FRONT=14.; EYE_RADIUS=3.5
    BASE_ROWS,MIRROR_OF,ROWS,TWEENS=rows([('rear',20,75),('browse',20,95)])

    def ear_socket(self,s):return (-17.,s*13.,-17.)
    def leg_root_height(self,leg):return -1. if leg.kind=='hind' else -3.

    def pose(self,row,i,n):
        t=frame_phase(i,n,row=='browse'); w=math.tau*t
        if row in ('rear','browse'):
            k=math.sin(math.pi*t)**2 if row=='rear' else 1.
            # Rotate about the planted hindquarters, not the middle of the barrel.
            a=-57*k; pivot=(-45.,0.); delta=add(pivot,tuple(-v for v in rot(pivot,a)))
            return MammalPose(dx=delta[0],bob=delta[1],tilt=a,rear=k,nod=14*k+4*math.sin(w)*k,feed=(.5+.5*math.sin(w)) if row=='browse' else 0.,tail=10*k)
        p=super().pose(row,i,n)
        if row=='run':return replace(p,bob=p.bob*.42,tilt=p.tilt*.45)
        if row=='notice':return replace(p,bob=-1.,tilt=-5.,nod=-9.)
        if row=='hit':return replace(p,bob=p.bob*.35,tilt=p.tilt*.4)
        return p

    def leg_pose(self,p,leg,yaw):
        if not p.rear:return super().leg_pose(p,leg,yaw)
        P=projection(yaw)
        root=add((p.dx,p.bob),rot((leg.x,self.leg_root_height(leg)),p.tilt))
        if leg.kind=='fore':
            # Hang the long forearms from the shoulder, then hook upward at browse.
            goal=add(root,(16+24*p.feed,72-26*p.feed))
            target=lerp_point((leg.x+3,self.a.height-6),goal,1-(1-p.rear)**2)
            pitch=(46-63*p.feed)*p.rear
        else:
            target=(leg.x-2,self.a.height-6);pitch=0.
        j,a,f=articulated(root,target,leg.lengths,(2.8,7.),1 if leg.kind=='hind' else -1,pitch)
        Q=lambda q:add(self.rest_origin(yaw),P(q[0],leg.z,q[1]))
        return LegPose(Q(root),Q(j),Q(a),Q(f),Q(target),pitch*math.cos(math.radians(yaw)))

    def tail_points(self,p):
        if not p.rear:return super().tail_points(p)
        rest=tuple(a+p.tail*(.45+.55*i/3)-p.tilt*.40 for i,a in enumerate(self.TAIL_ANGLES))
        # Broad tail braces the pelvis as the body rears; no length change.
        angles=tuple(a+(b-a)*p.rear for a,b in zip(rest,(176.,167.,145.,132.)))
        return tail_chain(self.TAIL_ROOT,self.TAIL_LENGTHS,angles)

    def draw_torso(self,c,p,yaw):
        co=self.a.coat;B=lambda a,b:blend(a,b,yaw)
        with c.part('torso',at=self.origin(p,yaw),degrees=p.tilt,key=('torso',yaw)):
            outline=B(self.BODY_SIDE,self.BODY_FRONT)
            c.poly(fur_outline(outline,{0,1,2,3,4,5,7,8,9,10,11,12},4.1),co.base,co.ink,1.7)
            upper=[lerp_point(outline[j],(0,0),.13) for j in range(1,7)]
            lower=[lerp_point(outline[j],(0,0),.53) for j in range(6,0,-1)]
            # Break the flank highlight into long locks that fall toward
            # the belly, instead of a solid angular dorsal stripe.
            ragged=[]
            for j,q in enumerate(lower):
                ragged.extend([q,lerp_point(q,(q[0]-6.,24.),.17+.06*(j%2))])
            c.poly(upper+ragged,co.light,None)
            shade=[lerp_point(outline[j],(0,0),.08) for j in range(7,13)]
            edge=[lerp_point(outline[j],(0,0),.66) for j in range(12,6,-1)]
            c.poly(shade+edge,co.shade,None)
            for j in range(2,12):
                x,y=lerp_point(outline[j],(0.,0.),.34)
                line(c,[(x-6,y-7),(x-5,y),(x-2,y+6)],co.shade,.9)
                line(c,[(x+1,y-6),(x+2,y+1),(x+5,y+7)],co.shade,.75)

    def draw_leg(self,c,p,leg,yaw):
        g=self.leg_pose(p,leg,yaw);co=self.a.coat
        near=leg.side==1 or yaw>72
        col,light=(co.base,co.light) if near else (co.far,co.far_light)
        ra,rb,rc=(r*(1. if near else .88) for r in leg.radii)
        name=leg.name
        def locks(c,left,right,length):
            # Clumps follow the long axis of the limb and end in tapered
            # tips. Keep the shared limb outline and joint overlap intact.
            for k,j in ((2,0),(4,1),(3,2),(7,0),(8,2)):
                f=.17+j*.24
                a=lerp_point(left[k],right[k],f)
                mid=lerp_point(left[k+1],right[k+1],f+.025)
                tip=lerp_point(left[min(k+4,11)],right[min(k+4,11)],f+.12)
                line(c,[a,mid,tip],tint(col,co.shade,.56),.85)
            # A broad highlight follows the length of the forearm.
            a=[lerp_point(left[k],right[k],.12) for k in range(2,10)]
            b=[lerp_point(left[k],right[k],.28) for k in range(2,10)]
            c.poly(a+b[::-1],tint(col,light,.28),None)
        self.draw_foot(c,name,g.foot,g.angle,yaw,leg,near)
        limb_segment(c,name+'_lower',g.knee,g.ankle,rb,rc,col,tint(col,light,.28),co.shade,parent=name+'_upper',markings=locks,mark_key='sloth_locks')
        limb_segment(c,name+'_upper',g.root,g.knee,ra,rb,col,tint(col,light,.42),co.shade,parent='torso',extension=5.,markings=locks,mark_key='sloth_locks')

    def face_markings(self,c,B,yaw):
        co=self.a.coat
        shape(c,B([(-12,-11),(-5,-18),(10,-17),(22,-11),(35,-7),(37,5),(20,12),(2,16),(-11,10)],
                  [(-17,-10),(-9,-17),(0,-19),(9,-17),(18,-10),(21,6),(12,14),(0,17),(-14,12)]),'#c5a47e')
        shape(c,B([(27,-7),(35,-6),(39,0),(36,6),(28,9),(23,4),(23,-2)],
                  [(-9,-4),(0,-7),(9,-4),(12,3),(8,10),(0,12),(-9,10)]),'#816652',None)

    def paint_paw(self,c,B,leg,col):
        edge=self.a.coat.ink
        shape(c,B([(-11,-8),(-4,-12),(6,-9),(14,-5),(17,2),(12,6),(0,6),(-11,3)],
                  [(-11,-8),(-7,-12),(7,-12),(11,-6),(13,2),(8,6),(-8,6),(-13,2)]),col,edge,1.4)
        # In stance the long unguals curve forward, not through the ground.
        for j in range(3):
            x,y=B([(10-j*2,1+j*1.8)],[((j-1)*7,3)])[0]
            L=24-j*3 if leg.kind=='fore' else 9-j
            side=[(-3,-4),(4,-7),(L*.58,-7),(L,-1),(L*.78,3),(L*.35,0),(0,2)]
            front=[(-2,-4),(2,-4),(3,0),(2,4),(0,5),(-1,1),(-2,0)]
            shape(c,[(x+u,y+v) for u,v in B(side,front)],'#dbc49f',edge,.9)

ART=MegatheriumArt(TARGET_NAME,ANATOMY,META)
ACTOR_METADATA=ART.ACTOR_METADATA
FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
