"""Varanid anatomy: spatial limb, neck and tail chains, locally painted parts.

Coordinates follow yaw_camera (lateral, down, forward). The two monitors
share anatomical construction rather than a flattened silhouette. Profiles
own their proportions, pigment, gait and attack choreography. The limb
solver and continuous segment painter are the established quadruped tools.
The continuous deforming axial skin is sampled into a local part raster.
The head and jaw are independently posed at authoring time but sampled
with the axial skin, so a texture swap cannot detach the skull. Limbs
remain separately articulated runtime parts.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import frame_phase, two_bone_ik_spatial, yaw_camera, sub
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from ._rat_parts import limb_segment
from ._varanid_skin import raster_skin
from . import _art_cast_kit as K

ROWS = list(K.ENEMY_ROWS) + [('turnaround', 5, 85), ('swim', 12, 85)]
LOOPS = K.LOOPS | {'swim'}
TAIL_N = 14
INK = '#292c25'
TONGUE = '#9973a3'
TOOTH = '#e9dfc2'


@dataclass(frozen=True)
class Varanid:
    name: str
    frame: tuple[int, int]
    half_body: float
    body_height: float
    body_width: float
    stand_height: float
    neck_lengths: tuple[float, float]
    neck_width: float
    skull_length: float
    skull_width: float
    skull_height: float
    tail_segment: float
    tail_height: float
    tail_width: float
    fore_lengths: tuple[float, float]
    hind_lengths: tuple[float, float]
    foot_length: float
    leg_mass: float
    gape: float
    gait: Gait
    swim_amp: float
    attack: str
    bite_frame: int
    attack_frame_ms: int
    attack_frames: int
    pattern: str
    hide: str
    light: str
    shade: str
    far: str
    belly: str
    markings: str
    eye: str
    claw: str


WATER = Varanid('water_monitor', (448, 208), 47, 15, 16, 36,
                (19, 18), 10, 40, 10.0, 9.8, 10.4, 11.5, 8.5,
                (22, 23), (25, 24), 15, 1.0, 34, Gait(25, .67, 6, swing='cosine'),
                39, 'snap', 7, 65, 20, 'ocelli', '#51544b', '#7e8170', '#373d36', '#3c413b',
                '#b4af85', '#d6c477', '#d8a74e', '#51483a')
MEGALANIA = Varanid('megalania', (544, 248), 61, 24, 25, 46,
                    (23, 21), 16, 52, 16, 15.5, 12.3, 18, 14,
                    (28, 29), (33, 29), 19, 1.46, 43, Gait(29, .75, 5.5, swing='cosine'),
                    26, 'lunge', 8, 70, 23, 'mottled', '#767660', '#929279', '#4b5142', '#4e5548',
                    '#c3b891', '#bdb58c', '#d4a34e', '#c5b99a')


@dataclass(frozen=True)
class Pose:
    x: float = 0.
    height: float = 0.
    pitch: float = 0.
    neck_lift: float = 0.
    neck_extend: float = 0.
    jaw: float = 0.
    tongue: float = 0.
    eyes: str = 'open'
    phase: float = 0.
    walking: bool = False
    swimming: bool = False
    sway: float = 0.
    tail_raise: float = 0.
    tail_sweep: float = 0.
    collapse: float = 0.
    fade: float = 1.
    alarm: bool = False
    snap: bool = False


def plus(a, b):
    return tuple(x+y for x,y in zip(a,b))


def minus(a, b):
    return tuple(x-y for x,y in zip(a,b))


def mix(a, b, t):
    return tuple(x+(y-x)*t for x,y in zip(a,b))


def shape(c, pts, fill, edge=None, width=1.4):
    c.poly(catmull_rom_path(pts, steps=5), fill, edge, width)


def curve(c, pts, color, width=1.0):
    c.line(catmull_rom_path(pts, closed=False, steps=5), color, width)


def hull(points):
    """Convex silhouette of a rounded loft, preserving the axial taper."""
    pts = sorted(set(points))
    def cross(o,a,b):
        return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
    def half(items):
        out=[]
        for p in items:
            while len(out)>1 and cross(out[-2],out[-1],p)<=0:
                out.pop()
            out.append(p)
        return out
    return half(pts)[:-1]+half(pts[::-1])[:-1]


def axis_step(length, pitch, lateral_angle=0.):
    a,b=math.radians(pitch),math.radians(lateral_angle)
    return (length*math.cos(a)*math.sin(b), length*math.sin(a), length*math.cos(a)*math.cos(b))


def angle(a,b):
    return math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))


class VaranidArt:
    LOOPS = LOOPS

    def __init__(self, species: Varanid, metadata):
        self.s=species
        self.TARGET_NAME=species.name
        self.ROWS = [(row, species.attack_frames, species.attack_frame_ms) if row == 'attack_side'
                     else (row, n, ms) for row, n, ms in ROWS if row != 'windup']
        self.TWEENS = [row for row, _, _ in self.ROWS if row not in ('turnaround', 'attack_side')]
        self.FRAME_SIZE=species.frame
        self.GROUND=species.frame[1]-23.
        # The pivot is over the ribcage, not the centre of the extended tail.
        self.CENTER=species.frame[0]//2
        self.ACTOR_METADATA=metadata
        metadata['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}
        half=round(species.half_body)
        self.BODY_BOX=(self.CENTER-half,round(self.GROUND-species.stand_height-species.body_height),
                       self.CENTER+half+1,round(self.GROUND+1))

    def bite_pose(self, p, i, n):
        s = self.s
        bite = s.bite_frame
        quick = s.attack == 'snap'
        if i < bite - 2:
            weight = math.sin(math.pi/2 * min(1., (i+1)/(bite-2)))
            return replace(p, x=(-3 if quick else -7)*weight, pitch=(-3 if quick else -8)*weight,
                           neck_lift=(35 if quick else 28)*weight,
                           jaw=(.26 if quick else .8)*weight, eyes='narrow',
                           tail_raise=(.72 if quick else .18)*weight)
        if i < bite + 2:
            step = i - bite + 2
            return replace(p, x=((0,2,5,4) if quick else (0,7,16,17))[step],
                           pitch=((-2,0,2,2) if quick else (-5,-2,2,3))[step],
                           neck_lift=((24,8,1,4) if quick else (20,8,-6,-8))[step],
                           neck_extend=(.28,.64,1.,.92)[step], jaw=(.49,.88,0.,.02)[step],
                           tail_raise=(.45,.19,.05,0.)[step] if quick else .13,
                           tail_sweep=(10,16,14,6)[step], eyes='narrow', snap=i==bite)
        weight = 1-(i-bite-2)/(n-bite-3)
        return replace(p, x=(3 if quick else 15)*weight, pitch=weight,
                       neck_lift=(8 if quick else -6)*weight, neck_extend=.76*weight,
                       tail_sweep=5*weight, eyes='narrow')

    def pose(self, row, i, n):
        s=self.s
        t=frame_phase(i,n,row in LOOPS)
        a=math.tau*t
        p=Pose(height=s.stand_height,phase=t)
        if row=='idle':
            return replace(p,height=p.height+.7*math.sin(a),neck_lift=2*math.sin(a),
                           tongue=1. if i in (2,3) else 0.,eyes='shut' if i==5 else 'open',sway=2.)
        elif row=='walk':
            return replace(p,height=p.height+1.2*abs(math.sin(2*a)),pitch=1.2*math.sin(2*a),
                           neck_lift=2.5*math.sin(a+.4),walking=True,sway=7.,tongue=1. if i==6 else 0.)
        elif row=='notice':
            k=math.sin(math.pi*min(1.,t*1.35))
            return replace(p,neck_lift=30*k,eyes='wide',alarm=True,
                           tongue=k if s.attack=='snap' else 0.,jaw=.28*k if s.attack=='lunge' else 0.)
        elif row=='attack_side':
            return self.bite_pose(p,i,n)
        elif row=='hit':
            k=math.sin(math.pi*(i+1)/(n+1))
            return replace(p,x=-6*k,neck_lift=26*k,jaw=.35*k,eyes='shut',tail_raise=.3*k)
        elif row=='death':
            k=min(1.,t/.7); k=k*k*(3-2*k)
            return replace(p,height=p.height-(p.height-s.body_height-5)*k,neck_lift=-13*k,
                           collapse=k,eyes='shut',fade=max(0.,1-max(0.,t-.7)/.3))
        elif row=='swim':
            return replace(p,height=p.height+12,neck_lift=-3,swimming=True,sway=s.swim_amp)
        else:
            return p

    def camera(self,view,*,with_depth=False):
        projection = yaw_camera({'side':90,'quarter':43,'front':0}[view],self.CENTER,
                                depth_to_y={'side':.12,'quarter':.16,'front':.12}[view])
        return projection if with_depth else projection[0]

    def root_point(self,p,lat,y,x):
        a=math.radians(p.pitch)
        return (lat,self.GROUND-4-p.height+y*math.cos(a)+x*math.sin(a),
                p.x+x*math.cos(a)-y*math.sin(a))

    def neck_geometry(self,p):
        s=self.s
        points=[self.root_point(p,0,-s.body_height*.17,s.half_body*.76)]
        # Straightening the elbow of the neck extends the head without
        # scaling the axial skeleton. Pitch is independent of tongue/jaw.
        a=(-28+21*p.neck_extend-p.neck_lift*.70+p.pitch,
           -2-2*p.neck_extend-p.neck_lift*1.15+p.pitch)
        for j,L in enumerate(s.neck_lengths):
            points.append(plus(points[-1],axis_step(L,a[j],p.sway*.17*math.sin(math.tau*p.phase))))
        return points, a[-1]+1

    def tail_geometry(self,p):
        s=self.s
        points=[self.root_point(p,0,s.body_height*.27,-s.half_body*.83)]
        for j in range(TAIL_N):
            u=(j+1)/TAIL_N
            wave=math.sin(math.tau*p.phase-j*.47)
            # Swimming undulation is lateral, not vertical. The land tail
            # follows the alternating pelvis yaw. Whipping curls progressively
            # from base to tip, and the floor limits pitch rather than length.
            yaw=180+p.sway*u**.95*wave+p.tail_sweep*math.sin(u*math.pi*.85)
            pitch=(27*(1-u)-4*u)*(1-p.collapse)
            if p.swimming:
                pitch=1.8*(1-u)
            else:
                pitch-=p.tail_raise*(29+27*math.sin(math.pi*u))
            r=.4+s.tail_height*(1-u)**1.3
            limit=self.GROUND-4-r-1.5-points[-1][1]
            if s.tail_segment*math.sin(math.radians(pitch))>limit:
                pitch=math.degrees(math.asin(max(-1,min(1,limit/s.tail_segment))))
            points.append(plus(points[-1],axis_step(s.tail_segment,pitch,yaw)))
        return points

    def leg_geometry(self,p,fore,near):
        s=self.s
        sign=-1 if near else 1
        L=s.fore_lengths if fore else s.hind_lengths
        x=s.half_body*(.74 if fore else -.77)
        root=self.root_point(p,sign*s.body_width*.56,s.body_height*.17,x)
        stride,lift=0.,0.
        if p.walking:
            stride,lift=s.gait.foot_offset(p.phase,(0 if fore==near else .5))
        if p.swimming:
            goal=(sign*s.body_width*1.02,root[1]+L[1]*.28,root[2]-L[0]*.95)
        else:
            goal=(sign*s.body_width*(1.44+.48*p.collapse),self.GROUND-8-lift-2.0*(s.leg_mass-1),
                  x+p.x+stride+(7 if fore else -6)+(10 if fore else -10)*p.collapse)
        pole=(sign*.72,-.82,-1.45 if fore else 1.45)
        knee,ankle=two_bone_ik_spatial(root,goal,*L,pole=pole)
        return root,knee,ankle,goal,L

    def _local(self,points,anchor,project):
        return [sub(project(v),anchor) for v in points]

    def draw_leg(self,c,p,fore,near,view):
        s=self.s; P=self.camera(view)
        a,b,d,_,_=self.leg_geometry(p,fore,near)
        a2,b2,d2=map(P,(a,b,d))
        name=('near' if near else 'far')+('_fore' if fore else '_hind')
        col,light=(s.hide,s.light) if near or view=='front' else (s.far,s.shade)
        m=s.leg_mass
        widths=((7.8,4.7,2.8) if fore else (10.6,5.8,3.0))
        r0,r1,r2=(r*m for r in widths)
        limb_segment(c,name+'_upper',a2,b2,r0,r1,col,light,INK,parent='torso')
        limb_segment(c,name+'_lower',b2,d2,r1,r2,col,light,INK,parent=name+'_upper')
        if near or view=='front':
            length=math.dist(a2,b2)
            L=max(4,4*round(length/4))
            with c.part(name+'_scales',at=a2,degrees=angle(a2,b2)-90,parent=name+'_upper',
                        scale_y=length/L,key=('limb_scales',fore,view,L)):
                for j in range(3):
                    c.oval(((-1)**j*r0*.30,L*(.27+j*.18)),1.1*m,.8*m,s.markings,None)

        # A real splayed five-digit foot. Digits are defined in the ground
        # plane and are projected with the rest of the animal.
        sign=-1 if near else 1
        length=s.foot_length
        with c.part(name+'_foot',at=d2,parent=name+'_lower',key=('foot',view,fore,near,p.swimming)):
            c.oval((0.,0.),r2*1.55,r2*.95,col,INK,1.15)
            for j,(lat,forward) in enumerate([(-.55,.36),(-.32,.81),(0,1.),(.33,.84),(.63,.43)]):
                start=(sign*lat*r2*.85,0.,1.)
                tip=(sign*lat*length,2.8,forward*length)
                if p.swimming:
                    tip=(tip[0]*.8,tip[1]-2,-tip[2]*.75)
                ps,pt=(sub(P(plus(d,v)),d2) for v in (start,tip))
                mid=mix(ps,pt,.55); mid=(mid[0],mid[1]-1.1)
                base=mix(mid,pt,.68)
                c.line([ps,mid,base],INK,3.1*m)
                c.line([ps,mid,base],col,1.9*m)
                c.line([base,pt],s.claw,1.5*m)

    def draw_skin(self,c,p,view):
        # Paint the continuous loft before assembling its head and jaw.
        anchor=self.camera(view)(self.root_point(p,0,0,0))
        # Exclude cosmetic/limb-only state from the raster key.
        key=('axial_skin',view,p.pitch,p.neck_lift,p.neck_extend,p.sway,
             p.phase if p.sway else 0.,p.tail_raise,p.tail_sweep,p.collapse,
             p.swimming,p.height)
        with c.part('skin_surface',at=anchor,key=key):
            if not c.cached:
                im,offset=raster_skin(self,p,view,anchor,c.s,INK)
                origin=tuple(round(v*c.s)+o for v,o in zip(c.center,offset))
                c.local.image.alpha_composite(im,origin)

    def head_frame(self,p):
        points,pitch=self.neck_geometry(p)
        base=points[-1]
        a=math.radians(pitch)
        def W(x,y,z):
            return plus(base,(z,x*math.sin(a)+y*math.cos(a),x*math.cos(a)-y*math.sin(a)))
        return base,pitch,W

    def bite_hitbox(self):
        s = self.s
        frames = [{'poly': []} for _ in range(s.attack_frames)]
        P = self.camera('side')
        for i in (s.bite_frame, s.bite_frame+1):
            p = self.pose('attack_side', i, s.attack_frames)
            _, _, W = self.head_frame(p)
            frames[i]['poly'] = [P(W(u*s.skull_length,v*s.skull_height,-s.skull_width*.43))
                                 for u,v in ((.52,-.34),(.92,-.37),(1.04,.05),(1.01,.34),(.57,.43))]
        xs, ys = zip(*(point for frame in frames for point in frame['poly']))
        return {'frames': frames, 'poly': [(min(xs), min(ys)), (max(xs), min(ys)),
                                          (max(xs), max(ys)), (min(xs), max(ys))]}

    def draw_head(self,c,p,view):
        s=self.s;P=self.camera(view);base,pitch,W=self.head_frame(p)
        anchor=P(base)
        # Axial skull loft. The eyes are on its lateral orbital surfaces,
        # and the paired nostrils on the tapered muzzle. They do not slide
        # when turning from side to quarter/front.
        def Q(x,y,z):return sub(P(W(x,y,z)),anchor)
        L,H,B=s.skull_length,s.skull_height,s.skull_width
        sections=[(-.21,.48,.78),(-.08,.84,1.),(.18,1.,1.),(.40,.86,.84),(.68,.65,.65),(.93,.48,.51),(1.,.31,.38)]
        # Upper skull is flat along the oral edge, arched above the eyes.
        pts=[]
        for u,h,b in sections:
            for j in range(17):
                th=math.pi*j/16
                pts.append(Q(u*L,1.0-H*h*math.sin(th),B*b*math.cos(th)))
        upper=hull(pts)
        hinge=W(.07*L,1.0,0.);jaw_anchor=P(hinge)
        aa=math.radians(pitch+p.jaw*s.gape)
        def J(x,y,z):
            return sub(P(plus(hinge,(z,x*math.sin(aa)+y*math.cos(aa),x*math.cos(aa)-y*math.sin(aa)))),jaw_anchor)
        lower=hull([J(u*L,y*H,z*B) for u,y,z in [(-.18,-.03,-.66),(-.18,-.03,.66),(-.17,.46,-.61),(-.17,.46,.61),(.12,.60,-.84),(.12,.60,.84),(.48,.40,-.65),(.48,.40,.65),(.88,.11,-.42),(.88,.11,.42),(.91,0,-.37),(.91,0,.37)]])
        # The teeth and jaw rotate together. A gap remains between them;
        # no oversized triangular mouth fill masks the bite silhouette.
        with c.part('jaw',at=jaw_anchor,parent='head',key=('jaw',view,round(pitch,5),round(p.jaw,5))):
            c.poly(lower,s.belly,INK,1.35)
            if p.jaw>.12 and view!='front':
                for j in range(6):
                    x=(.22+j*.105)*L
                    c.poly([J(x,.05*H,-.43*B),J(x+1.5,-.28*H,-.43*B),J(x+3,.04*H,-.43*B)],TOOTH,None)
            if view!='front':
                for j in range(4):
                    x=(.24+j*.145)*L
                    c.line([J(x,.12*H,-.49*B),J(x-1,.35*H,-.49*B)],s.shade,1.)
        with c.part('head',at=anchor,parent='skin_surface',key=('head',view,round(pitch,5),p.jaw>.12)):
            shape(c,upper,s.hide,None)
            if view=='front':
                c.line(upper+[upper[0]],INK,1.35)
            else:
                # Leave the back of the skull continuous with the neck.
                for v,w in zip(upper,upper[1:]+upper[:1]):
                    if max(v[0],w[0])>1.5:
                        c.line([v,w],INK,1.25)
            if view!='front':
                c.poly([Q(u*L,-H*h,z*B) for u,h,z in [(-.08,.83,-.22),(.18,1.,0),(.4,.84,0),(.74,.60,0),(.94,.37,0),(.83,.42,-.35),(.49,.59,-.54),(.16,.75,-.56)]],s.light,None)
                c.line([Q(.12*L,.4,-B*.81),Q(.45*L,.7,-B*.81),Q(.95*L,.3,-B*.42)],s.shade,1.1)
                for j in range(4):
                    c.oval(Q((.02+j*.16)*L,-H*.36,-B*(.88-j*.10)),1.0*s.leg_mass,.8*s.leg_mass,s.markings,None)
                c.oval(Q(-.04*L,-H*.15,-B*.89),1.8*s.leg_mass,2.0*s.leg_mass,s.shade,INK,.7)
            else:
                shape(c,[Q(.27*L,-.76*H,-.62*B),Q(.68*L,-.56*H,-.47*B),Q(.98*L,-.18*H,-.22*B),Q(.98*L,-.18*H,.22*B),Q(.68*L,-.56*H,.47*B),Q(.27*L,-.76*H,.62*B),Q(.17*L,-.95*H,0)],s.light)
                for sign in (-1,1):
                    curve(c,[Q(.27*L,-.51*H,sign*.73*B),Q(.59*L,-.38*H,sign*.53*B),Q(.94*L,-.10*H,sign*.30*B)],s.shade,.8)
            if p.jaw>.12 and view!='front':
                for j in range(7):
                    x=(.23+j*.1)*L
                    c.poly([Q(x,.6,-.49*B),Q(x+1.4,H*.31,-.49*B),Q(x+2.8,.6,-.49*B)],TOOTH,None)
        with c.part('face',at=anchor,parent='head',key=('face',view,round(pitch,5),p.eyes)):
            eyes=[(-1,1.)] if view=='side' else [(1,.56),(-1,1.)] if view=='quarter' else [(1,.94),(-1,.94)]
            for sign,sc in eyes:
                # Far eye partly foreshortens into the opposite brow.
                pt=Q(.29*L,-H*.56,sign*.74*B)
                r=2.55*s.leg_mass*sc
                c.oval(pt,r+.7,r*.83+.65,s.shade,None)
                if p.eyes=='shut':
                    c.line([(pt[0]-r,pt[1]),(pt[0]+r,pt[1]+.3)],INK,1.2)
                else:
                    ry=r*({'wide':.95,'open':.76,'narrow':.49}[p.eyes])
                    c.oval(pt,r,ry,s.eye,INK,.75)
                    c.oval((pt[0]+(.45 if view!='front' else 0),pt[1]),r*.53,ry*.90,INK,None)
                    c.disk((pt[0]-.4,pt[1]-.7),.65*sc,'#f7e9bd',None)
            for sign in ((-1,) if view=='side' else (-1,1)):
                pt=Q(.87*L,-H*.30,sign*.42*B)
                c.oval(pt,1.3*s.leg_mass,.85*s.leg_mass,INK,None)
        if p.tongue>.12 and p.jaw<.15:
            with c.part('tongue',at=anchor,parent='head',key=('tongue',view,round(pitch,5),round(p.tongue,5))):
                a0=Q(.98*L,.2,0);a1=Q(L+10*p.tongue,1.4,0)
                c.line([a0,a1],TONGUE,1.8)
                for sign in (-1,1):
                    c.line([a1,Q(L+15*p.tongue,1.4+sign*1.7,sign*2.)],TONGUE,1.25)
        return P(W(L,0.,0.))

    def draw_axial_body(self,c,p,view):
        """Sample the deforming spine and its head together.

        Local skin rasters change discretely in the runtime. A separately
        interpolated head could otherwise outrun its sampled neck on a
        quick bite, or on a transition between clips. Only this continuous
        anatomical group is sampled; the four limbs remain runtime tracks.
        """
        P=self.camera(view)
        anchor=P(self.root_point(p,0,0,0))
        # The inner scene only records the authored local geometry. Its
        # draw operations are assembled into one local raster, not a frame.
        # Cache the complete axial pose but not the absolute horizontal
        # position or whole-frame effects.
        key=('axial_body',view,replace(p,x=0.,alarm=False,snap=False,fade=1.,walking=False))
        with c.part('torso',at=anchor,key=key):
            if not c.cached:
                local=PartScene(self,subpixel=True)
                self.draw_skin(local,p,view)
                self.draw_head(local,p,view)
                base=tuple(round(v*c.s) for v in anchor)
                center=tuple(round(v*c.s) for v in c.center)
                for draw in local.ops:
                    # All axial paint is in the projected coordinate frame;
                    # jaw rotation and skin deformation are already solved.
                    assert draw.degrees==0. and draw.scale_y==1.
                    at=tuple(round(a-b+o-pivot) for a,b,o,pivot in
                             zip(draw.at,base,center,draw.pivot))
                    c.local.image.alpha_composite(draw.image,at)
        points,pitch=self.neck_geometry(p)
        return P(plus(points[-1],axis_step(self.s.skull_length,pitch)))

    def draw_scene(self,row,i,n,view='side'):
        p=self.pose(row,i,n)
        c=PartScene(self,subpixel=True)
        self.draw_leg(c,p,False,False,view)
        if view!='front':self.draw_leg(c,p,True,False,view)
        if view=='front':self.draw_leg(c,p,False,True,view)
        tip=self.draw_axial_body(c,p,view)
        if view!='front':self.draw_leg(c,p,False,True,view)
        if view=='front':self.draw_leg(c,p,True,False,view)
        self.draw_leg(c,p,True,True,view)
        if p.alarm:
            with c.part('notice',at=(tip[0]-15, max(18,tip[1]-40)),key='notice'):
                c.poly([(-2,-8),(2,-8),(1,2),(-1,2)],'#dc5341',INK,1.0)
                c.disk((0,6),1.8,'#dc5341',INK,.7)
        if p.snap:
            with c.part('snap',at=tip,key='snap'):
                for j in (-1,0,1):c.line([(4,j*5),(13,j*10)],'#f3e7c5',1.5)
        return c,p

    def render_frame(self,row,i,n):
        if row=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
            c,_=self.draw_scene(row,i,n,view)
            im=c.finish()
            return reflect(self,im) if i<2 else im
        else:
            c,p=self.draw_scene(row,i,n)
            im=c.finish()
            return rigdoc.faded_canvas(im,p.fade) if p.fade<1 else im

    def render(self,out_dir,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        transform={}
        out=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,
                        out_dir=out_dir,frame_size=self.FRAME_SIZE,auto_crop=False,
                        actor_metadata=self.ACTOR_METADATA,
                        body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
                        animation_key_map={r:r for r,_,_ in self.ROWS},pose_bodies='authored',
                        attack_hitboxes={'attack_side': self.bite_hitbox()},
                        parts=True,frame_transform_out=transform,tween_rows=self.TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,out,transform,
                                  out_dir,tween_rows=self.TWEENS,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())
