"""Articulated ursids with plantigrade paws and species-specific proportions.

Use the existing quadruped IK and continuous limb painter. Each species owns
its skull, shoulder height, fur, feet, gait and attack strategy. Add an
instance with dataclasses.replace and its own actor metadata; no new motion
solver or renderer is necessary. The side contours derive from the earlier
Asian black bear art. The SVG Bear Mauler and the bipedal stuffed-toy
Hunny Horror retain their own authored rigs.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring import rigdoc
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, frame_phase, lerp_point, rotate_point as rot, smooth_track
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.curves import bezier, catmull_rom_path
from ...core.measure import body_metrics_for_box
from ._quadruped_contours import articulated
from ._rat_parts import limb_segment
from . import _art_cast_kit as K

FRAME_SIZE = (368, 320)
GROUND = 295.
CENTER = 184.
ROWS = K.ENEMY_ROWS + [('turnaround', 5, 85)]
TWEENS = [row for row, _, _ in ROWS if row != 'turnaround']
MAUL_FRAMES = 26
MAUL_FRAME_MS = 80
MAUL_CONTACT = range(11, 13)
SWIPE_FRAMES = 18
SWIPE_FRAME_MS = 80
SWIPE_CONTACT = range(8, 10)
PHASES = {'near_hind': 0., 'near_fore': .75, 'far_hind': .5, 'far_fore': .25}


@dataclass(frozen=True)
class Coat:
    base: str
    light: str
    shade: str
    far: str
    far_light: str
    ink: str
    muzzle: str
    muzzle_light: str
    ear: str
    claw: str
    chest: str | None = None
    mantle_tip: str | None = None


@dataclass(frozen=True)
class Species:
    name: str
    coat: Coat
    span: float  # pelvis to shoulder
    height: float  # hip height above sole
    shoulder: float  # withers rise above pelvis
    rump: float  # rump volume above pelvis
    depth: float  # belly below pelvis
    width: float  # transverse chest half-width
    head: float  # skull half-width
    forehead: float
    muzzle: float
    ear: float
    ruff: float
    leg: float  # limb radii multiplier
    claw: float
    gait: Gait
    attack: str  # slam or swipe
    fore_lengths: tuple[float,float]
    hind_lengths: tuple[float,float]
    head_drop: float = 0.  # Neck carriage, independent of skull dimensions.


CAVE = Species('cave_bear', Coat('#77513b','#aa8060','#583d30','#4c382e','#785b49',
    '#342923','#9f7955','#c2a080','#5f493c','#ded1b6',mantle_tip='#c6a17a'),
    100, 76, 73, 40, 38, 45, 27, 43, 35, 10, .82, 1.20, 6.0,
    Gait(24,.76,7,swing='cosine'),'slam',(34,31),(34,29),head_drop=10.)
MOON = Species('asian_black_bear', Coat('#383639','#5d5858','#201f23','#252427','#484547',
    '#241c1b','#a08060','#b7956e','#715e58','#e8decc','#eee4c6'),
    96, 66, 61, 45, 35, 41, 24, 30, 25, 13, 1.25, 1.08, 4.2,
    Gait(27,.70,8,swing='cosine'),'swipe',(30,28),(30,26))


def shape(c, pts, color, edge=None, width=1.6):
    c.spline_polygon(pts, color, edge, width, steps=8)


def line(c, pts, color, width=1.1):
    c.spline_line(pts, color, width, steps=6)


@dataclass(frozen=True)
class Pose:
    root: tuple[float,float]
    pitch: float=0.
    nod: float=0.
    rear: float=0.
    jaw: float=0.
    eye: str='open'
    phase: float|None=None
    # World-relative forepaw directions when upright. None means contact.
    near_reach: float|None=None
    far_reach: float|None=None
    fold: float=0.
    opacity: float=1.
    alarm: bool=False
    impact: bool=False


class UrsidArt:
    FRAME_SIZE,GROUND,ROWS,TWEENS=FRAME_SIZE,GROUND,ROWS,TWEENS

    def __init__(self,species,metadata):
        if species.attack not in ('slam','swipe'):
            raise ValueError(species.attack)
        self.s=species
        self.TARGET_NAME=species.name
        frames, ms = (MAUL_FRAMES, MAUL_FRAME_MS) if species.attack == 'slam' else (SWIPE_FRAMES, SWIPE_FRAME_MS)
        self.ROWS = [(row, frames, ms) if row == 'attack_side' else (row, n, ms)
                     for row, n, ms in ROWS if row != 'windup']
        self.TWEENS = [row for row in TWEENS if row not in ('windup', 'attack_side')]
        self.ACTOR_METADATA={**metadata,'animation_bindings':{
            **metadata['animation_bindings'],
            'locomotion.turnaround':{'animation':'turnaround','events':[]}}}
        # Grounded torso bounds, independent of raised arms or reach.
        half=round(species.span*.5+species.head*.85+20)
        self.BODY_BOX=(round(CENTER-half),round(GROUND-species.height-species.shoulder-12),
                       round(CENTER+half),round(GROUND+1))

    @property
    def rest(self):
        return (CENTER-self.s.span*.5,GROUND-self.s.height)

    def maul_pose(self, i, n):
        x, y = self.rest
        landing = MAUL_CONTACT.start
        if i < landing - 3:
            rise = math.sin(math.pi / 2 * min(1., (i + 1)/5))
            return Pose((x+5*rise,y+7*rise),pitch=-68*rise,nod=42*rise,rear=rise*.94,
                        jaw=25*rise,near_reach=-46,far_reach=-30,eye='narrow')
        if i < MAUL_CONTACT.stop:
            step = i - landing + 3
            rear = (.90, .70, .49, .24, .02)[step]
            return Pose((x+(6,9,12,15,17)[step],y+(8,7,6,6,7)[step]),
                        pitch=-70*rear+(3 if step == 4 else 0),nod=44*rear,
                        rear=rear,jaw=(27,25,21,15,13)[step],eye='narrow',
                        near_reach=(-39,-11,18,32,None)[step],far_reach=(-27,0,26,37,None)[step],
                        impact=i==landing+1)
        weight=1-(i-MAUL_CONTACT.stop)/(n-MAUL_CONTACT.stop-1)
        return Pose((x+14*weight,y+7*weight),pitch=3*weight,nod=8*weight,
                    jaw=12*weight,eye='narrow')

    def swipe_pose(self, i, n):
        x, y = self.rest
        rear = smooth_track(i, [(0, 0.08), (3, .93), (5, .93), (7, .57), (8, .44),
                               (9, .30), (11, .23), (14, .08), (n-1, 0.)])
        reach = smooth_track(i, [(0, 42), (2, -140), (5, -195), (6, -106), (7, -25),
                                (8, 26), (9, 34), (11, 57), (13, 67)])
        lead = smooth_track(i, [(0, 0), (4, 5), (8, 15), (9, 17), (13, 8), (n-1, 0)])
        pitch = -61 * rear
        return Pose((x + lead, y + 7*rear), pitch=pitch, nod=48*rear, rear=rear,
                    jaw=27*rear, eye='narrow', near_reach=reach if 1 <= i <= 13 else None,
                    far_reach=42 if 1 <= i < 9 else None, impact=i in SWIPE_CONTACT)

    def pose(self,row,i,n):
        s=self.s; x,y=self.rest
        t=frame_phase(i,n,row in K.LOOPS); a=math.tau*t
        if row=='idle':
            return Pose((x,y+math.sin(a)*.7),nod=2*math.sin(a),eye='shut' if i==4 else 'open')
        if row=='walk':
            return Pose((x,y-1.0+1.4*math.cos(2*a)),pitch=1.6*math.sin(2*a),
                        nod=3*math.sin(a-.7),phase=t)
        if row=='notice':
            if s.attack=='swipe':
                r=(.10,.50,.86,.76)[i]
                return Pose((x+10*r,y+5*r),pitch=-69*r,nod=45*r,rear=r,
                            near_reach=38 if r>.2 else None,far_reach=54 if r>.2 else None,
                            eye='wide',alarm=i in (1,2))
            k=math.sin(math.pi*min(1.,t*1.3))
            return Pose((x,y+2*k),pitch=-2*k,nod=-16*k,jaw=21*k,eye='wide',alarm=i in (1,2))
        if row=='attack_side':
            if s.attack=='slam':
                return self.maul_pose(i,n)
            return self.swipe_pose(i, n)
        if row=='hit':
            k=math.sin(math.pi*(i+1)/(n+1))
            return Pose((x-6*k,y+2*k),pitch=-3*k,nod=-13*k,jaw=13*k,eye='shut')
        if row=='death':
            f=min(1.,t/0.72)
            return Pose((x-4*f,y+(s.height-s.depth-12)*f),pitch=4*f,nod=12*f,
                        eye='shut',fold=f,opacity=1-max(0.,t-.75)/.25)
        if row=='turnaround':
            return Pose(self.rest)
        raise ValueError(row)

    def body_point(self,p,pt):
        return add(p.root,rot(pt,p.pitch))

    def leg_specs(self,view):
        s=self.s; h=s.span; w=s.width
        if view=='side':
            return [('far_hind',(4,6),-9,-8,False,False),
                    ('far_fore',(h-5,3),h-11,-8,True,False),
                    ('near_hind',(0,9),7,0,False,True),
                    ('near_fore',(h-2,4),h+6,0,True,True)]
        if view=='quarter':
            return [('far_hind',(-h*.36,5),-h*.43,-15,False,False),
                    ('far_fore',(h*.42,4),h*.50,-12,True,False),
                    ('near_hind',(-h*.40,9),-h*.36,-4,False,True),
                    ('near_fore',(h*.10,7),h*.15,0,True,True)]
        return [('far_hind',(-w*.66,9),-w*.78,-16,False,False),
                ('near_hind',(w*.66,9),w*.78,-16,False,True),
                ('far_fore',(-w*.69,6),-w*.74,0,True,False),
                ('near_fore',(w*.69,6),w*.74,0,True,True)]

    def leg_lengths(self,spec,view):
        _,root,x,depth,fore,near=spec
        a,b=self.s.fore_lengths if fore else self.s.hind_lengths
        # Author shorter projected chains for the receding limbs. In the
        # front view the elbow and hock bend mostly along the viewing axis.
        if view=='front':
            projected=math.hypot(x-root[0],self.s.height+depth-13-root[1])+1.4
            scale=projected/(a+b)
        else:
            scale=1. if view=='side' else (.96 if fore else .86)
        return a*scale,b*scale

    def leg_geometry(self,p,spec,view='side'):
        name,local,x,depth,fore,near=spec
        s=self.s
        root=self.body_point(p,local)
        lengths=self.leg_lengths(spec,view)
        lift=0.; angle=0.
        if p.phase is not None:
            dx,lift=s.gait.foot_offset(p.phase,PHASES[name]);x+=dx
            angle=-lift*.75
        # Feet use a separate depth row and do not follow the body bob.
        center=self.rest[0] if view=='side' else CENTER
        if fore:
            x+=max(0.,p.root[0]-center) if p.rear<.1 else 0.
        if p.fold:
            x+=p.fold*(-18 if fore else 27)
        target=(center+x,GROUND-7+depth-lift)
        reach=p.near_reach if near else p.far_reach
        if fore and reach is not None:
            # The arm is loaded back, then extends ahead of the shoulder.
            # Use its length to set reach; no stretched IK target.
            d=(lengths[0]+lengths[1])* (.84 if reach<-70 else .85)
            theta=math.radians(reach)
            target=add(root,(d*math.cos(theta),d*math.sin(theta)))
            angle=reach-15 if reach<30 else 30
        elif fore and p.rear>0:
            # Before the landing, blend into the ground support pose.
            raised=add(root,(32,28))
            target = lerp_point(target, raised, min(1., p.rear * 2))
        distal=(0.,6.) if view=='front' else (4.,6.)
        bend=-1 if fore else 1
        if view=='front':bend=-1 if x<0 else 1
        knee,ankle,foot=articulated(root,target,lengths,distal,bend,angle)
        return root,knee,ankle,foot,angle,target

    def paw_hitbox(self):
        count, active = (MAUL_FRAMES, MAUL_CONTACT) if self.s.attack == 'slam' else (SWIPE_FRAMES, SWIPE_CONTACT)
        frames = [{'poly': []} for _ in range(count)]
        near_fore = next(spec for spec in self.leg_specs('side') if spec[4] and spec[5])
        w = 14.4*self.s.leg
        for i in active:
            pose = self.pose('attack_side', i, count)
            _, _, _, foot, angle, _ = self.leg_geometry(pose, near_fore)
            points = [(0, -10), (.91*w, -5), (1.10*w+self.s.claw*.74, 2),
                      (.93*w, 7), (-.66*w, 7)]
            frames[i]['poly'] = [add(foot, rot(point, angle)) for point in points]
        xs, ys = zip(*(point for frame in frames for point in frame['poly']))
        return {'frames': frames, 'poly': [(min(xs), min(ys)), (max(xs), min(ys)),
                                          (max(xs), max(ys)), (min(xs), max(ys))]}

    def paw(self,c,name,at,angle,fore,near,view):
        s=self.s; p=s.coat; w=(14.4 if fore else 13.0)*s.leg
        col=p.base if near or view=='front' else p.far
        light=p.light if near or view=='front' else p.far_light
        with c.part(name+'_paw',at=at,degrees=angle,parent=name+'_wrist',key=('paw',fore,near,view)):
            if view=='front':
                shape(c,[(-w,-5),(-w*.64,-11),(0,-13),(w*.66,-10),(w,-4),
                         (w*.97,4),(w*.65,7),(-w*.65,7),(-w*.97,4)],col,p.ink,1.5)
                for j in range(5):
                    x=(j-2)*w*.36
                    c.oval((x,3.8),w*.22,3.5,col,p.ink,.65)
                    shape(c,[(x-1.6,5),(x+1.9,5),(x+1.2,7+s.claw*.12),(x-.8,7+s.claw*.09)],p.claw,p.ink,.7)
            else:
                # Full heel and broad sole, unlike a digitigrade cat paw.
                shape(c,[(-w*.70,-8),(-w*.35,-12),(w*.20,-10),(w*.50,-6),
                         (w*.91,-4),(w*1.10,0),(w*.93,5),(w*.36,7),(-w*.66,7),(-w*.82,2)],col,p.ink,1.6)
                shape(c,[(-w*.51,-6),(-w*.12,-9),(w*.34,-6),(w*.68,-3),(w*.25,-3),(-w*.35,-2)],light)
                for j in range(4):
                    xx=w*(.47+.16*j); yy=-3+j*2.1
                    c.poly(bezier((xx,yy),(xx+s.claw*.65,yy-.7),(xx+s.claw,yy+.7),(xx+s.claw*.85,yy+2.5),10)+[(xx+s.claw*.37,yy+1.5),(xx-.6,yy+1.4)],p.claw,p.ink,.65)
                line(c,[(-w*.5,4),(0,5),(w*.63,4)],p.shade,1.)

    def draw_leg(self,c,p,spec,view):
        name,_,_,_,fore,near=spec
        s=self.s; co=s.coat
        root,knee,ankle,foot,angle,_=self.leg_geometry(p,spec,view)
        col,light=(co.base,co.light) if near or view=='front' else (co.far,co.far_light)
        radii=(17,12.5,9.3) if fore else (23,14.0,9.2)
        a,b,d=(r*s.leg*(1 if near or view=='front' else .86) for r in radii)
        if view=='front':a*=.86 if fore else .90
        self.paw(c,name,foot,angle,fore,near,view)
        limb_segment(c,name+'_wrist',ankle,foot,d,d*.84,col,light,co.ink,parent=name+'_lower')
        limb_segment(c,name+'_lower',knee,ankle,b,d,col,light,co.ink,parent=name+'_upper')
        self.upper_leg(c,name,root,knee,a,b,col,light,fore,near,view)

    def upper_leg(self,c,name,root,knee,a,b,col,light,fore,near,view):
        # Round shoulder/haunch masses cover the root. The open end overlaps
        # the lower segment instead of drawing a circular joint or a seam.
        dx,dy=knee[0]-root[0],knee[1]-root[1]
        length=math.hypot(dx,dy)
        angle=math.degrees(math.atan2(-dx,dy))
        L=4*round(length/4)
        with c.part(name+'_upper',at=root,degrees=angle,scale_y=length/L,
                    key=('ursid_upper',fore,near,view,a,b,L),parent='torso'):
            top=-a*.60
            left=bezier((0,top),(-a*1.28,top),(-a*1.13,L*.33),(-b*.83,L+b*.23),16)
            right=bezier((b*.83,L+b*.23),(a*.85,L*.63),(a*1.14,top*.65),(0,top),16)
            c.poly(left+right,col,None)
            # A soft outside contour, open where the leg meets the shin.
            c.line(left[3:-2],self.s.coat.shade,1.3)
            c.line(right[2:-3],self.s.coat.shade,1.2)
            if near:
                shape(c,[(-a*.74,L*.10),(-a*.43,top*.55),(a*.12,top*.52),
                         (a*.37,-a*.11),(-a*.05,-a*.06),(-a*.44,L*.27)],light)

    def side_torso(self,c,p):
        # The contour and moon marking descend from the previously polished
        # Asian black bear. Species dimensions transform anatomical regions,
        # not the entire image. The cave bear has a taller withers region.
        s=self.s; co=s.coat
        def B(points):
            out=[]
            for x,y in points:
                weight=max(0.,min(1.,(x-65)/61))
                sy=(s.rump/35*(1-weight)+s.shoulder/49*weight) if y<102 else s.depth/29
                out.append(((x-58)*s.span/74,(y-102)*sy))
            return out
        def paint(points,color,edge=None):c.poly(B(points),color,edge,2.0)
        with c.part('torso',at=p.root,degrees=p.pitch,key='side_torso'):
            outline=bezier((30,100),(25,84),(44,68),(65,67),16)
            outline+=bezier((65,67),(84,62),(104,52),(126,53),16)[1:]
            outline+=bezier((126,53),(146,53),(162,72),(158,95),14)[1:]
            outline += [(155,105),(151,116),(145,114),(143,122),(137,119),(131,126)]
            outline+=bezier((131,126),(111,133),(83,128),(57,124),16)[1:]
            outline+=bezier((57,124),(38,122),(27,113),(30,100),12)[1:]
            paint(outline,co.base,co.ink)
            paint(bezier((31,105),(57,119),(109,123),(151,104),18)+[(151,116),(145,114),(143,122),(137,119),(131,126),(106,129),(77,128),(52,122),(37,116)],co.shade)
            paint(bezier((35,91),(50,73),(75,67),(104,63),14)+bezier((104,63),(119,57),(135,58),(146,69),14)[1:]+
                  bezier((146,69),(126,64),(114,69),(99,74),14)[1:]+bezier((99,74),(81,79),(57,76),(45,91),16)[1:],co.light)
            if co.mantle_tip:
                # Pale-tipped fur follows the high shoulder ridge.
                ridge=[(94,57),(99,55),(103,53),(108,54),(112,50.5),(116,52),
                       (121,49.5),(124,52),(129,51),(133,53),(138,54),(142,60)]
                paint(catmull_rom_path(ridge+[(130,58),(111,59)],steps=5),co.light,co.ink)
                paint(catmull_rom_path([(103,54),(112,51.5),(115,54),(121,50.5),(124,53),(129,52),
                       (132,54),(125,55),(113,56),(106,57)],steps=5),co.mantle_tip)
            # Three elongated coat locks and a chest fringe, not stripes.
            for x,y,length in [(53,91,8),(75,88,9),(113,75,12),(132,80,11)]:
                l=length*s.ruff
                paint(bezier((x+3,y-3),(x+3,y+1),(x-1,y+l*.7),(x-5,y+l),10)+
                      bezier((x-5,y+l),(x-2,y+l*.4),(x-1,y+1),(x+3,y-3),10)[1:],co.shade)
    def side_chest(self,c,p):
        s=self.s; co=s.coat
        if not co.chest:
            return
        # The pale fur lies on the brisket, on top of the mane and behind
        # the upper foreleg. Keep its full V visible under the throat.
        def local(pts):
            return [((x-58)*s.span/74,(y-102)*(s.shoulder/49 if y<102 else s.depth/29))
                    for x,y in pts]
        # On the reared bear, the chest opens toward the observer. Rotate
        # the V in the body plane, as in the original swipe animation.
        anchor=(s.span*92/74,0.)
        angle=p.pitch+40*p.rear
        at=self.body_point(p,anchor)
        if p.rear:
            at=add(at,rot((-11*p.rear,2*p.rear),p.pitch))
        with c.part('moon_mark',at=at,degrees=angle,parent='torso',key='side_moon'):
            def paint(pts,col):c.poly([(x-anchor[0],y-anchor[1]) for x,y in local(pts)],col,None)
            crescent=bezier((126,78),(138,81),(144,91),(148,99),13)
            crescent+=bezier((148,99),(153,94),(155,85),(156,79),12)[1:]
            crescent += [(159,83),(160,89),(158,94),(159,96),(155,104),(151,113),(148,115),(145,112),(141,106),(138,97),(134,94),(134,90),(130,86)]
            paint(crescent,co.chest)
            paint([(148,99),(154,92),(156,79),(159,83),(159,96),(155,104),(151,113)],'#c8ba96')


    def torso(self,c,p,view):
        s=self.s; co=s.coat; h=s.span; r=s.rump; sh=s.shoulder; d=s.depth; w=s.width
        if view=='side':
            self.side_torso(c,p)
            return
        with c.part('torso',at=p.root,degrees=p.pitch,key=('torso',view)):
            if view=='quarter':
                outer=[(-h*.67,4),(-h*.66,-r*.54),(-h*.46,-r),(-h*.22,-r-2),(h*.06,-sh+4),
                       (h*.28,-sh),(h*.51,-sh+12),(h*.64,-3),(h*.52,d-2),(h*.18,d+5),
                       (-h*.15,d),(-h*.47,d-5)]
                mantle=[(-h*.57,-r*.55),(-h*.39,-r+4),(-h*.20,-r+2),(h*.07,-sh+8),(h*.28,-sh+4),
                        (h*.49,-sh+15),(h*.30,-sh+17),(h*.06,-sh+20),(-h*.24,-r+17),(-h*.48,-r+14)]
                shade=[(-h*.61,5),(-h*.40,15),(-h*.10,d-5),(h*.24,d-5),(h*.55,2),
                       (h*.49,d-3),(h*.18,d+1),(-h*.18,d-3),(-h*.45,d-8)]
                shoulder=[(-h*.02,-sh+16),(h*.29,-sh+12),(h*.42,-14),(h*.39,7),(h*.19,15),(h*.01,7)]
                marks=[(-h*.50,-12),(-h*.31,-22),(-h*.10,-r+7),(h*.09,-sh+11),(h*.30,-sh+13),(-h*.35,6),(h*.07,7),(h*.31,5)]
            else:
                outer=[(-w,4),(-w*1.04,-18),(-w*.78,-sh+4),(-w*.42,-sh-3),(0,-sh-5),
                       (w*.42,-sh-3),(w*.78,-sh+4),(w*1.04,-18),(w,4),(w*.81,d-5),(0,d+5),(-w*.81,d-5)]
                mantle=[(-w*.90,-15),(-w*.65,-sh+7),(-w*.35,-sh+2),(0,-sh-1),
                        (w*.35,-sh+2),(w*.65,-sh+7),(w*.90,-15),(w*.50,-sh+19),(0,-sh+18),(-w*.50,-sh+19)]
                shade=[(-w*.91,6),(-w*.52,17),(0,19),(w*.52,17),(w*.91,6),
                       (w*.73,d-5),(0,d+1),(-w*.73,d-5)]
                shoulder=[(-w*.80,-17),(-w*.58,-sh+14),(-w*.34,-17),(-w*.48,11),(-w*.75,7)]
                marks=[(-w*.72,-15),(-w*.45,-24),(w*.72,-15),(w*.45,-24),(-w*.62,8),(w*.62,8)]
            # A single continuous barrel, with a sculpted shoulder and rump.
            shape(c,outer,co.base,co.ink,2.2)
            shape(c,mantle,co.light)
            if co.mantle_tip:
                if view=='quarter':
                    tuft=[(h*.02,-sh+6),(h*.09,-sh+1),(h*.15,-sh+3),
                          (h*.20,-sh-4),(h*.25,-sh+1),(h*.31,-sh-2),
                          (h*.40,-sh+6),(h*.29,-sh+8),(h*.15,-sh+11)]
                else:
                    tuft=[(-w*.55,-sh+7),(-w*.32,-sh),(-w*.15,-sh+3),
                          (0,-sh-3),(w*.15,-sh+3),(w*.32,-sh),(w*.55,-sh+7),
                          (w*.26,-sh+9),(0,-sh+8),(-w*.26,-sh+9)]
                c.poly(tuft,co.mantle_tip,None)
            shape(c,shade,co.shade)
            shape(c,shoulder,co.shade)
            if view=='front':shape(c,[(-x,y) for x,y in shoulder],co.shade)
            # Shoulder mass is defined by irregular, short fur ridges.
            for j,(x,y) in enumerate(marks):
                line(c,[(x,y),(x-2,y+3),(x-4,y+6)],co.shade,.9+j%3*.15)
                if j<6:line(c,[(x+3,y-4),(x+2,y-1),(x,y+1)],co.light,1.)
            # Small tapered tufts at the brisket and ruff; no regular sawtooth hem.
            if view!='front':
                xx=h*.44
                for j in range(4):
                    yy=-sh*.25+j*5
                    shape(c,[(xx-11,yy-7),(xx,yy-4),(xx+3*s.ruff,yy+5),(xx-6,yy+4)],co.base)
            # The crescent is a chest marking, not a stripe across the flank.
            if co.chest:
                if view=='front':
                    shape(c,[(-w*.60,-6),(-w*.37,-3),(0,5),(w*.37,-3),(w*.60,-6),
                             (w*.41,7),(0,19),(-w*.41,7)],co.chest)
                elif view=='quarter':
                    shape(c,[(h*.12,-3),(h*.30,5),(h*.47,-1),(h*.52,-8),
                             (h*.51,8),(h*.31,20),(h*.17,9)],co.chest)

    def head_position(self,p,view):
        s=self.s
        drop=s.head_drop*(1-.75*p.rear)
        if view=='side':return add(self.body_point(p,(s.span*88/74+drop*.4,-s.shoulder*22/49+drop)),(7*p.rear,3*p.rear))
        if view=='quarter':return self.body_point(p,(s.span*.32+drop*.4,-s.shoulder*.78+drop))
        return self.body_point(p,(0,-s.shoulder*.85+drop))

    def ear(self,c,at,angle,view,near,offset):
        s=self.s; co=s.coat; e=s.ear
        loc=add(at,rot(offset,angle))
        sc=1. if near or view=='front' else .78
        col=co.base if near or view=='front' else co.far
        with c.part('near_ear' if near else 'far_ear',at=loc,degrees=angle,parent='head',key=('ear',near,view)):
            c.oval((0,0),e*sc,e*.94*sc,col,co.ink,1.8)
            c.oval((0,-1),e*.63*sc,e*.59*sc,co.ear,co.shade,1.)
            shape(c,[(-e*.65*sc,e*.45*sc),(-e*.2*sc,e*.11*sc),(e*.4*sc,e*.19*sc),(e*.65*sc,e*.56*sc),(0,e*.81*sc)],col)

    def side_head_point(self,x,y):
        s=self.s
        sx=s.head/19; sy=s.forehead/24
        # Compress or extend the muzzle beyond the brow without changing
        # the cranium or the eye location.
        return (sx*(x-.20*max(0.,x-17))+(s.muzzle-25)*max(0.,x-17)/25,sy*y)

    def side_ruff(self,c,p):
        s=self.s; co=s.coat; at=self.head_position(p,'side'); angle=p.pitch+p.nod
        def poly(pts,col,edge=None,width=1.4):
            c.poly([self.side_head_point(x,y) for x,y in pts],col,edge,width)
        # Tufts frame the skull and join the shoulder mane.
        with c.part('ruff',at=at,degrees=angle,parent='head',key='side_ruff'):
            ruff=bezier((-27,-5),(-30,-18),(-15,-31),(2,-26),14)
            ruff+=bezier((2,-26),(12,-25),(19,-10),(15,9),14)[1:]
            ruff += [(13,15),(8,18),(5,25),(0,22),(-4,29),(-9,24),(-14,27),(-16,21),(-23,23),(-22,15),(-29,17),(-26,8),(-31,9)]
            poly([(x,y if y<9 else 9+(y-9)*s.ruff) for x,y in ruff],co.base)
            poly(bezier((-26,-7),(-25,-20),(-13,-26),(-2,-23),12)+bezier((-2,-23),(1,-22),(3,-21),(5,-20),8)[1:]+bezier((5,-20),(-9,-18),(-16,-12),(-20,-2),14)[1:]+[(-25,7)],co.light)
            poly(bezier((-26,8),(-17,14),(-4,14),(8,18),14)+[(5,25),(0,22),(-4,29),(-9,24),(-14,27),(-16,21),(-23,23)],co.shade)
    def side_head(self,c,p):
        # The short muzzle, fur-lined ears and cheek mane retain the moon
        # bear drawing. Skull height, muzzle length and ear size remain
        # independent for other ursids.
        s=self.s; co=s.coat; at=self.head_position(p,'side'); angle=p.pitch+p.nod
        Q=self.side_head_point
        def points(pts):return [Q(x,y) for x,y in pts]
        def poly(pts,col,edge=None,width=1.4):c.poly(points(pts),col,edge,width)
        def ink(pts,col,width=1.1):c.line(points(pts),col,width)
        # The ears are behind the skull, not circular discs on top of it.
        self.ear(c,at,angle,'side',False,Q(16,-24))
        self.ear(c,at,angle,'side',True,Q(-7,-22))
        hinge=Q(9,7); jloc=add(at,rot(hinge,angle))
        with c.part('jaw',at=jloc,degrees=angle+p.jaw,parent='head',key=('side_jaw',p.jaw>7)):
            def jpoly(pts,col,edge=None,width=1.4):
                c.poly([(x-hinge[0],y-hinge[1]) for x,y in points(pts)],col,edge,width)
            jaw=bezier((8,5),(17,7),(25,7),(34,5.6),12)+bezier((34,5.6),(35,12),(27,16),(19,16),12)[1:]+[(10,13),(5,9)]
            jpoly(jaw,co.muzzle,co.ink)
            jpoly(bezier((9,9),(16,13),(27,13),(32,9),12)+[(28,14),(20,16),(11,13)],co.shade)
            if p.jaw>7:
                jpoly([(27,7),(29,2.2),(31.3,6.7)],'#f4e9d4',co.ink,.65)
        with c.part('head',at=at,degrees=angle,parent='torso',key='side_skull'):
            skull=bezier((-13,-6),(-12,-21),(4,-26),(16,-21),16)
            skull+=bezier((16,-21),(24,-19),(25,-11),(29,-8),12)[1:]
            skull+=bezier((29,-8),(35,-7),(41,-4),(41,0),12)[1:]
            skull+=bezier((41,0),(42,5),(36,8),(29,7),12)[1:]
            skull += [(20,7),(12,9),(5,12),(-2,10),(-10,6)]
            poly(skull,co.base)
            ink(skull[7:-2],co.ink,1.65)
            poly(bezier((-10,-8),(-5,-20),(6,-23),(16,-18),12)+[(21,-12),(15,-14),(8,-13),(1,-9),(-4,-7)],co.light)
            muzzle=bezier((20,-7),(27,-9),(37,-6),(40,-1),12)+bezier((40,-1),(41,5),(34,8),(27,7),12)[1:]+[(21,4),(19,-1)]
            poly(muzzle,co.muzzle)
            poly(bezier((21,-5),(26,-7),(33,-5),(36,-2),10)+[(34,1),(29,1),(25,0),(21,2)],co.muzzle_light)
            ink([(22,6.5),(29,7.6),(36,6)],co.ink,1.2)
            poly(bezier((33,-4),(36,-7),(41,-5),(42,-1),12)+bezier((42,-1),(42,2),(38,3),(35,1),10)[1:]+[(33,0)],'#1e1a1c')
            ink([(35.5,-3.7),(39,-3.2)],co.light,1.05)
        ex,ey=Q(17,-9.7)
        loc=add(at,rot((ex,ey),angle))
        with c.part('eye_0',at=loc,degrees=angle,parent='head',key=('side_eye',p.eye)):
            if p.eye=='shut':
                line(c,[(-4,0),(0,1.1),(4,-.3)],co.ink,1.5)
            else:
                ry={'open':2.6,'wide':3.3,'narrow':1.5}[p.eye]
                c.oval((0,0),4.4,ry+1.0,co.ink,None)
                c.oval((.7,0),2.7,ry,'#b1793e',None)
                c.oval((1.4,0),1.4,ry*.83,'#231d19',None)
                c.disk((.1,-.7),.8,'#f3e8d5',None)
        if p.jaw>7:
            with c.part('upper_teeth',at=at,degrees=angle,parent='head',key='side_teeth'):
                for x in (30,24):poly([(x,7),(x+1.4,12),(x+3.8,7)],'#f4e9d4',co.ink,.55)

    def draw_head(self,c,p,view):
        s=self.s; co=s.coat; h=s.head; f=s.forehead; m=s.muzzle
        if view=='side':
            self.side_head(c,p)
            return
        at=self.head_position(p,view); angle=p.pitch+p.nod if view=='side' else 0.
        if view=='quarter':
            ear_far=(h*.62,-f*.78); ear_near=(-h*.67,-f*.75)
            skull=[(-h*.97,1),(-h*.92,-f*.43),(-h*.62,-f*.88),(-h*.06,-f),
                   (h*.50,-f*.87),(h*.77,-f*.45),(h*1.04,-8),(h+13,0),
                   (h+11,13),(h*.48,21),(-h*.12,25),(-h*.79,18)]
            muzzle=[(-h*.05,-3),(h*.49,-11),(h+6,-9),(h+13,1),(h+8,13),(h*.20,18),(-h*.15,10)]
            jaw=[(-h*.30,7),(h*.48,10),(h+9,7),(h+11,14),(h*.55,23),(-h*.06,24),(-h*.44,17)]
            nose=(h+4,0);eye_specs=[(h*.61,-f*.37,2.8,2.6),(-h*.26,-f*.34,3.7,3.0)]
            mouth=[(h*.16,15),(h*.69,14),(h+8,9)]
        else:
            ear_far=(-h*.79,-f*.75);ear_near=(h*.79,-f*.75)
            skull=[(-h,4),(-h*.96,-f*.48),(-h*.64,-f*.89),(0,-f),(h*.64,-f*.89),
                   (h*.96,-f*.48),(h,4),(h*.74,19),(0,25),(-h*.74,19)]
            muzzle=[(-h*.67,2),(-h*.51,-9),(0,-15),(h*.51,-9),(h*.67,2),(h*.48,15),(0,20),(-h*.48,15)]
            jaw=[(-h*.58,9),(0,7),(h*.58,9),(h*.48,19),(0,24),(-h*.48,19)]
            nose=(0,-5);eye_specs=[(-h*.56,-f*.34,4,3.1),(h*.56,-f*.34,4,3.1)]
            mouth=[(-h*.42,12),(-h*.17,15),(0,11),(h*.17,15),(h*.42,12)]
        with c.part('ruff',at=at,degrees=angle,parent='head',key=('ruff',view)):
            r=h*s.ruff
            outline=[(-h*.74,-f*.5),(-h*1.02,-f*.22),(-h-r*.22,6),(-h*1.04,13),
                     (-h-r*.14,23),(-h*.61,20),(-h*.44,29),(0,25),(h*.44,29),
                     (h*.61,20),(h+r*.14,23),(h*1.04,13),(h+r*.22,6),(h*1.02,-f*.22),(h*.74,-f*.5)]
            shape(c,outline,co.base,co.ink,1.45)
            shape(c,[(-h*.93,4),(-h*.78,14),(-h*.47,19),(-h*.50,25),(-h*.86,18)],co.shade)
        self.ear(c,at,angle,view,False,ear_far)
        self.ear(c,at,angle,view,True,ear_near)
        # Jaw rotates about its hinge, leaving a real negative space at the gape.
        jloc=add(at,rot((0,5),angle))
        with c.part('jaw',at=jloc,degrees=angle+p.jaw,key=('jaw',view),parent='head'):
            shape(c,[(x,y-5) for x,y in jaw],co.muzzle,co.ink,1.5)
            if view!='front' and p.jaw>7:
                shape(c,[(h*.12,4),(jaw[2][0],1),(jaw[3][0]-2,5),(h*.35,12),(0,9)],'#574044')
                shape(c,[(h*.20,9),(h*.48,6),(jaw[2][0]-4,5),(h*.62,10)],'#af7777')
                c.poly([(jaw[2][0]-5,3),(jaw[2][0]-1,1),(jaw[2][0]-1,7)],'#f3e7cd',co.ink,.6)
        with c.part('head',at=at,degrees=angle,key=('head',view),parent='torso'):
            shape(c,skull,co.base,co.ink,1.9)
            if view=='front':
                shape(c,[(-h*.82,-f*.45),(-h*.49,-f*.82),(0,-f*.9),(h*.49,-f*.82),(h*.82,-f*.45),(0,-f*.60)],co.light)
            else:
                shape(c,[(-h*.78,-f*.32),(-h*.49,-f*.76),(0,-f*.9),(h*.36,-f*.70),(h*.25,-f*.48),(-h*.28,-f*.52)],co.light)
            shape(c,muzzle,co.muzzle)
            nx,ny=nose
            if view=='front':
                shape(c,[(nx-10,ny-3),(nx,ny-6),(nx+10,ny-3),(nx+9,ny+3),(nx,ny+8),(nx-9,ny+3)],'#28242a',co.ink,.9)
                line(c,[(nx,ny+7),(nx,ny+16)],co.ink,1.05)
            else:
                shape(c,[(nx-6,ny-6),(nx+4,ny-6),(nx+7,ny-1),(nx+4,ny+5),(nx-3,ny+4),(nx-7,ny)],'#28242a',co.ink,.9)
            line(c,[(nx-3,ny-4),(nx+2,ny-4)],'#777078',1.)
            line(c,mouth,co.ink,1.3)
            if view!='front':
                line(c,[(-h*.65,4),(-h*.42,11),(-h*.18,13)],co.shade,1.25)
                line(c,[(nx-17,ny+3),(nx-11,ny+5),(nx-7,ny+4)],co.muzzle_light,1.1)
                for j in range(3):c.disk((nx-14+j*3,ny+6+(j%2)*2),.8,co.shade,None)
        for j,(x,y,rx,ry) in enumerate(eye_specs):
            loc=add(at,rot((x,y),angle))
            with c.part('eye_'+str(j),at=loc,degrees=angle,parent='head',key=('eye',view,j,p.eye)):
                c.oval((0,0),rx+1.9,ry+1.7,co.shade,None)
                if p.eye=='shut':line(c,[(-rx,0),(0,1),(rx,0)],co.ink,1.5)
                else:
                    ht=ry*(.65 if p.eye=='narrow' else 1.13 if p.eye=='wide' else 1.)
                    c.oval((0,0),rx,ht,'#9c7544',co.ink,.85)
                    c.oval((rx*.22 if view!='front' else 0,0),rx*.55,ht*.92,'#25232a',None)
                    c.disk((-.5,-ht*.32),.9,'#f5e9d4',None)
                    line(c,[(-rx-1,-ht*.6),(0,-ht-1.6),(rx+1,-ht*.35)],co.base,2.0)

    def draw_scene(self,row,i,n,view='side'):
        p=self.pose(row,i,n)
        if view!='side':p=Pose((CENTER,self.rest[1]))
        c=PartScene(self,subpixel=True)
        specs=self.leg_specs(view)
        # A small stump of a tail appears on the rump in side and oblique views.
        if view!='front':
            loc=self.body_point(p,(-self.s.span*31/74 if view=='side' else -self.s.span*.58,
                                   -self.s.rump*16/35))
            with c.part('tail',at=loc,degrees=p.pitch,parent='torso',key=('tail',view)):
                shape(c,[(-10,-5),(-8,-9),(1,-8),(7,-2),(1,5),(-7,4)],self.s.coat.shade,self.s.coat.ink,1.3)
        for spec in specs[:2]:self.draw_leg(c,p,spec,view)
        self.torso(c,p,view)
        self.draw_leg(c,p,specs[2],view)
        if view=='side':
            self.side_ruff(c,p)
            self.side_chest(c,p)
        if view=='side' and p.near_reach is not None:
            self.draw_head(c,p,view)
            self.draw_leg(c,p,specs[3],view)
        else:
            self.draw_leg(c,p,specs[3],view)
            self.draw_head(c,p,view)
        if p.alarm:
            x,y=self.head_position(p,view)
            with c.part('notice_mark',at=(x,y-self.s.forehead-40),key='notice'):
                c.poly([(-3,-9),(3,-9),(2,2),(-2,2)],'#c64a39',self.s.coat.ink,.8)
                c.disk((0,7),2.3,'#c64a39',self.s.coat.ink,.8)
        if p.impact:
            if self.s.attack=='slam':
                with c.part('slam_cue',at=(p.root[0]+self.s.span+14,GROUND-7),key='slam'):
                    for j in range(3):
                        c.line([(-8+j*8,0),(-15+j*12,-8-j*2)],'#d8c6aa',1.7)
            else:
                _, _, _, paw, angle, _ = self.leg_geometry(p, specs[3], view)
                with c.part('swipe_cue',at=paw,degrees=angle,key='swipe'):
                    for j in range(3):
                        line(c,[(5+j*3,-17),(16+j*3,-12),(22+j*3,-4)],'#e6dbc6',1.6)
        return c,p

    def render_frame(self,row,i,n):
        if row=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
            c,_=self.draw_scene(row,i,n,view)
            im=c.finish()
            return reflect(self,im) if i<2 else im
        c,p=self.draw_scene(row,i,n)
        im=c.finish()
        return rigdoc.faded_canvas(im,p.opacity) if p.opacity<1 else im

    def render(self,out_dir,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        transform={}
        out=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,
            out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=self.ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
            animation_key_map={name:name for name,_,_ in self.ROWS},pose_bodies='authored',parts=True,
            attack_hitboxes={'attack_side': self.paw_hitbox()},
            frame_transform_out=transform,tween_rows=self.TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,out,transform,
            out_dir,tween_rows=self.TWEENS,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical',
            'canonical_transparent') if out.get(k)]+list(parts.values())
