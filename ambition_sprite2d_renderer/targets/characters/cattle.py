"""Domestic cattle: locally painted anatomical parts and configurable breeds.

Add a Breed entry to register another cattle target. Body dimensions, palette,
coat markings, horns and sex-specific anatomy belong to the breed. The walking
contacts, fixed-length limb chains and publication path are shared. Cattle are
not a recolor of the wild aurochs: this family has its own domestic anatomy.

For example, add a polled cow after BREEDS is declared and before ART is
constructed (dataclasses.replace keeps the inherited anatomy explicit):

    from dataclasses import replace
    BREEDS['polled_cow'] = replace(BREEDS['cow'], name='polled_cow',
                                  display='Polled Cow', horn=0,
                                  description='Hornless dairy cattle.')

The name must be unique. Set pattern='solid' for unmarked coats; palette
and silhouette dimensions may be replaced independently. An entirely new
marking pattern can be authored in torso/head without changing motion.

"""
from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

from ...authoring.part_scene import PartScene
from ...authoring.rig import add, rotate_point as rot, smooth_track as track, frame_phase
from ...authoring.surface_gait import sample_step
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.measure import body_metrics_for_box
from ...rigbuild.quadruped import WALK_PHASES, GALLOP_PHASES
from ._quadruped_contours import path, articulated
from ._rat_parts import limb_segment

Point = tuple[float, float]


@dataclass(frozen=True)
class Palette:
    coat: str
    light: str
    shade: str
    far: str
    patch: str
    patch_light: str
    muzzle: str
    muzzle_shade: str
    hoof: str
    horn: str
    horn_shade: str
    tuft: str
    ink: str


DAIRY = Palette('#f4e9d7','#fff7e9','#c9baaa','#a69a8e','#343238','#5b565b',
                '#dca4a0','#ad7275','#443b3b','#ead8b5','#b9a48c','#383438','#342b30')
RED = Palette('#ad613b','#cf8b5b','#82472f','#69402e','#f5e8d1','#fff5df',
              '#bb8377','#8d584f','#42352d','#e8d5af','#ae9274','#754733','#392922')
BLACK = Palette('#50403a','#796052','#382d2c','#2e2627','#dfc9a9','#f4e2c4',
                '#c4a88d','#987963','#2e292a','#ead8b5','#b8a184','#362a29','#2c2426')
BLUE = Palette('#427fa7','#70acc8','#305a80','#294c6c','#d3e6e9','#e7f2f4',
               '#b1c9d2','#7795aa','#303b50','#e8d9b7','#b9a98e','#244764','#233647')


@dataclass(frozen=True)
class Breed:
    name: str
    display: str
    palette: Palette
    sex: str = 'cow'  # cow, bull, or steer/working ox
    pattern: str = 'solid'  # solid, holstein, red_pied, blaze
    hip: float = 55.0   # distance aft of torso origin
    shoulder: float = 49.0
    rump: float = 28.0  # height above joint
    withers: float = 31.0
    belly: float = 35.0
    brisket: float = 31.0
    neck: float = 18.0  # half depth at neck base
    head: float = 1.0
    horn: float = 17.0
    horn_rise: float = 16.0
    horn_base: float = 4.5
    leg: float = 1.0
    mass: float = 1.0  # affects motion, not arbitrary sprite-wide scale
    description: str = 'Domestic cattle of the Western Dimension.'


BREEDS = {
    'cow': Breed('cow','Cow',DAIRY,pattern='holstein',hip=62,shoulder=47,
                 rump=32,withers=29,belly=38,brisket=27,neck=14,head=.98,
                 horn=12,horn_rise=12,horn_base=3.8,leg=.95,mass=.92,
                 description='Black-and-white dairy cow, with small horns, angular hips and a full udder.'),
    'bull': Breed('bull','Bull',BLACK,sex='bull',pattern='blaze',hip=53,shoulder=50,
                  rump=30,withers=43,belly=34,brisket=43,neck=27,head=1.09,
                  horn=30,horn_rise=27,horn_base=7.0,leg=1.09,mass=1.35,
                  description='A muscular dark bull, with a broad brow, deep chest and swept ivory horns.'),
    'texas_longhorn': Breed('texas_longhorn','Texas Longhorn',RED,sex='steer',pattern='red_pied',
                  hip=64,shoulder=50,rump=30,withers=33,belly=34,brisket=32,neck=19,
                  head=1.0,horn=63,horn_rise=24,horn_base=6.5,leg=1.01,mass=1.1,
                  description='Red-and-white range cattle with long outward-sweeping horns.'),
    'blue_ox': Breed('blue_ox','Blue Ox',BLUE,sex='steer',pattern='blaze',hip=66,shoulder=57,
                  rump=38,withers=49,belly=43,brisket=46,neck=30,head=1.17,
                  horn=42,horn_rise=29,horn_base=8,leg=1.16,mass=1.7,
                  description='An oversized blue working ox, with a thick neck, enormous shoulders and strong ivory horns.'),
}

ROWS = [('idle',8,130),('graze',12,120),('walk',12,100),('run',12,75),
        ('notice',4,110),('windup',6,90),('attack_side',8,75),
        ('hit',4,90),('death',8,110),('death_idle',1,200)]
LOOPS = {'idle','graze','walk','run','death_idle'}
TWEENS = ['idle','walk','run','graze']
PARENTS = {'tail':'torso','udder':'torso','neck':'torso','head':'neck',
           'horn_far':'head','horn_near':'head','ear_far':'head','ear_near':'head','jaw':'head'}
for side in ('far','near'):
    for kind in ('hind','fore'):
        leg = f'{side}_{kind}'
        PARENTS.update({leg+'_upper':'torso',leg+'_middle':leg+'_upper',
                        leg+'_cannon':leg+'_middle',leg+'_hoof':leg+'_cannon'})


class CattleArt:
    FRAME_SIZE = (384, 284)
    GROUND = 262.0

    def __init__(self, breed: Breed):
        self.b = breed
        self.p = breed.palette
        self.TARGET_NAME = breed.name
        self.BODY_BOX = (round(174-breed.hip-13), round(self.GROUND-6-78*breed.leg-breed.withers),
                         round(174+breed.hip+14), round(self.GROUND+1))
        self.ROWS = ROWS
        self.ACTOR_METADATA = self.metadata()

    def metadata(self):
        b = self.b
        traits = ['animal','domestic','quadruped','cattle','western','cloven_hooves','no_hands',b.sex]
        return {
            'actor': {'character_id':b.name,'display_name':b.display},
            'body': {'body_plan':'Quadruped','body_kind':'Large','mass_class':'Heavy',
                     'locomotion_hint':'Walk','traits':traits},
            'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
            'animation_bindings': {k:{'animation':a,'events':[]} for k,a in (
                ('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),
                ('action.melee.primary','attack_side'),('combat.hurt','hit'),('combat.death','death'))},
            'tags':traits,'authoring_description':b.description,
            'gameplay_description':'Grounded four-beat walking, galloping, grazing, hoof pawing, horn charge and recovery.'}

    def shape(self,c,pts,color,outline=True,w=1.7):
        c.poly(path(pts),color,self.p.ink if outline else None,w)

    def stroke(self,c,pts,color,w=1.3):
        c.line(path(pts),color,w)

    def torso(self,c,at,pitch):
        b,p = self.b,self.p
        h,s,r,w,belly,brisket=b.hip,b.shoulder,b.rump,b.withers,b.belly,b.brisket
        with c.part('torso',key='torso',at=at,degrees=pitch):
            # Rump, topline, withers, brisket, belly and flank: one contour.
            self.shape(c,[(-h-15,-8),(-h-20,-r+7),(-h-11,-r),(-h+2,-r),
                (-h+21,-r+1),(-15,-r+5),(4,-r+2),
                (22,-w+2),(s-8,-w-4),(s+6,-w),
                (s+24,-w+7),(s+30,-9),(s+23,10),
                (s+22,brisket-8),(s+7,brisket),(s-11,brisket),
                (s-32,brisket+4),(4,belly+5),(-18,belly),
                (-36,belly-4),(-h+13,21),(-h+1,26),
                (-h-12,31),(-h-21,10),(-h-15,-8)],p.coat,w=2.0)
            self.shape(c,[(-h-10,8),(-h+7,15),(-h+18,21),(-26,25),
                (-4,30),(25,30),(s-9,brisket-11),
                (s+3,brisket-20),(s+16,brisket-19),(s+21,brisket-24),
                (s+17,brisket-6),(s+5,brisket-2),(s-11,brisket-2),
                (8,belly+2),(-20,belly-3),(-37,belly-6),
                (-h+8,22),(-h-10,23),(-h-10,8)],p.shade,False)
            self.shape(c,[(-h-10,-12),(-h-13,-r+9),(-h-7,-r+4),(-h+3,-r+5),
                (-h+21,-r+7),(-18,-r+12),(2,-r+7),
                (23,-w+7),(s-5,-w+1),(s+9,-w+7),
                (s+20,-w+12),(s+18,-w+17),(s+9,-w+18),
                (s-11,-w+14),(23,-r+17),(3,-r+15),
                (-22,-r+12),(-h+6,-r+13),(-h-10,-12)],p.light,False)
            # All patches are wholly inside the authored silhouette. A breed
            # owns the marking vocabulary, not a randomly changing texture.
            if b.pattern in ('holstein','red_pied'):
                self.shape(c,[(-h+1,-r+4),(-h+21,-r+2),(-h+25,-14),(-h+18,-6),
                    (-h+12,2),(-h+22,11),(-h+9,16),(-h-1,20),(-h-9,8),(-h-9,-4),
                    (-h-12,-16),(-h-7,-r+6),(-h+1,-r+4)],p.patch,False)
                self.shape(c,[(-12,-r+9),(0,-r+7),(7,-r+10),(14,-r+9),
                    (29,-r+4),(39,-r+6),(40,-r+1),(49,-r+3),(s+11,-w+12),(s+16,-w+17),
                    (s+23,-13),(s+9,-8),(s+6,0),(s+7,12),(s-2,19),(s-17,17),
                    (s-26,12),(s-16,1),(s-29,-1),(s-42,-3),(-20,-11),(-12,-r+9)],p.patch,False)
                self.shape(c,[(-8,7),(-1,4),(9,8),(9,16),(7,24),(-1,26),(-9,20),
                    (-17,17),(-16,10),(-8,7)],p.patch,False)
            # Contour cues are anchored to the hip and shoulder rather than
            # drawn as equally spaced ribs or arbitrary stripes.
            self.stroke(c,[(-h+10,-r+9),(-h+24,-r+1),(-h+19,1),(-h+8,14)],p.shade,1.65)
            self.stroke(c,[(s-12,-w+12),(s+5,-w+17),(s+9,5),(s-9,18)],p.shade,2.0)
            self.stroke(c,[(-28,belly-8),(-11,belly-2),(9,belly-1),(26,belly-8)],p.shade,1.25)

    def udder(self,c,at,pitch):
        if self.b.sex!='cow': return
        p=self.p
        with c.part('udder',key='udder',at=at,degrees=pitch):
            self.shape(c,[(-20,-5),(-15,-14),(4,-15),(16,-6),(23,2),(20,16),(7,18),
                (-7,21),(-20,17),(-23,8),(-24,2),(-23,-2),(-20,-5)],'#d9a5a3',w=1.4)
            for x,y in ((-13,14),(2,17),(12,14)):
                self.shape(c,[(x-3,y-2),(x-4,y+2),(x-3,y+9),(x,y+9),
                              (x+4,y+9),(x+4,y+1),(x+3,y-2),(x+1,y-3),(x-1,y-3),(x-3,y-2)],'#c38986',w=1.0)

    def tail(self,c,at,pitch):
        p=self.p
        with c.part('tail',key='tail',at=at,degrees=pitch):
            self.shape(c,[(3,-4),(-10,-5),(-13,6),(-11,17),(-10,29),(-8,38),(-13,53),
                (-18,65),(-14,73),(-6,73),(-1,71),(0,64),(-3,59),
                (-1,46),(-3,30),(-5,19),(-7,8),(-1,4),(3,3),(7,0),(7,-3),(3,-4)],p.coat,w=1.4)
            self.shape(c,[(-13,53),(-21,61),(-21,72),(-24,79),(-15,78),(-11,84),(-7,78),
                (0,77),(2,66),(-3,59),(-6,56),(-10,55),(-13,53)],p.tuft,w=1.3)

    def leg(self,c,name,root,goal,angle,near,fore):
        b,p=self.b,self.p
        # Fixed-length three-link chains with an independently angled hoof.
        L=b.leg
        lengths=(33*L,30*L) if fore else (36*L,30*L)
        distal=(1*L,20*L) if fore else (5*L,20*L)
        knee,hock,hoof=articulated(root,goal,lengths,distal,-1 if fore else 1,angle)
        col=p.coat if near else p.far
        hi=p.light if near else p.shade
        upper,upper_hi=col,hi
        if b.pattern=='holstein' and fore and near:
            upper,upper_hi=p.patch,p.patch_light
        ra=(13 if fore else 19)*L; rb=(7.2 if fore else 9.5)*L; rc=4.7*L
        if near and b.sex!='cow' and fore:ra*=1.18
        limb_segment(c,name+'_upper',root,knee,ra,rb,upper,upper_hi,p.ink)
        limb_segment(c,name+'_middle',knee,hock,rb,rc,col,hi,p.ink)
        limb_segment(c,name+'_cannon',hock,hoof,rc,4.1*L,col,hi,p.ink)
        with c.part(name+'_hoof',key=('hoof',near,fore),at=hoof,degrees=angle):
            pts=[(-5*L,-5),(-3*L,-7),(4*L,-6),(8*L,3),(7*L,6),(-6*L,6),(-8*L,3)]
            c.poly(pts,p.hoof,p.ink,1.4)
            c.line([(2*L,-1),(2.6*L,5)],p.shade if near else p.ink,1.2)
            c.line([(-5*L,2),(-1*L,2)],'#9c8f83' if near else p.shade,1.1)

    def neck(self,c,at,angle,reach=0.):
        b,p=self.b,self.p; d=b.neck
        # The neck reaches through a shallow deforming shape rather than
        # pulling the head away from a fixed, rigid shoulder collar.
        def X(pts):return [(x+reach*max(0.,x)/49,y) for x,y in pts]
        with c.part('neck',key=('neck',round(reach,3)),at=at,degrees=angle):
            top=[(-24,-d+7),(-18,-d-4),(-7,-d-3),(5,-d+1),
                 (18,-d+3),(33,-d*.57-3),(45,-9),
                 (50,-5),(51,5),(48,10)]
            bottom=[(48,10),(45,15),(35,15),(29,20),
                    (21,d+11),(11,d+13),(0,d+7),
                    (-9,d+4),(-20,d-1),(-26,d-10)]
            self.shape(c,X(top+bottom[1:]+[(-29,3),(-28,-d+9),top[0]]),p.coat,False)
            self.stroke(c,X(top),p.ink,1.75)
            self.stroke(c,X(bottom),p.ink,1.65)
            self.shape(c,X([(-18,6),(-5,13),(10,15),(24,11),(32,7),(40,8),(45,11),
                (42,14),(32,17),(26,21),(18,d+9),(6,d+7),(-5,d+3),
                (-13,d-1),(-20,d-3),(-18,6)]),p.shade,False)
            if b.pattern=='holstein':
                self.shape(c,X([(7,-d+5),(17,-d+7),(24,-d+8),(28,-8),
                    (32,-2),(21,5),(19,10),(14,14),(6,12),(1,8),
                    (-3,2),(3,-5),(7,-d+5)]),p.patch,False)
            else:
                self.stroke(c,X([(-6,-d+5),(12,-d+4),(25,-d*.6),(36,-d*.45)]),p.light,1.8)
        return add(at,rot((39+reach*39/49,-2),angle))

    def head(self,c,at,angle,jaw,blink,ear):
        b,p=self.b,self.p; scale=b.head
        def sc(points):return [(x*scale,y*scale) for x,y in points]
        def shp(points,col,outline=True,w=1.5):self.shape(c,sc(points),col,outline,w)
        def line(points,col,w=1.3):self.stroke(c,sc(points),col,w)
        def A(x,y):return add(at,rot((x*scale,y*scale),angle))
        # Horns grow from opposite sides of the poll. In profile the outward
        # sweep projects differently on the two sides; no fake extruded face.
        def horn(near):
            L=b.horn; H=b.horn_rise; W=b.horn_base
            if L <= 0: return
            xsign=-1 if near else 1
            with c.part('horn_near' if near else 'horn_far',key=('horn',near),
                        at=A(-4 if near else 7,-16 if near else -20),degrees=angle*(.55 if L>45 else .85)):
                pts=[(0,W),(xsign*L*.33,W*1.15),(xsign*L*.73,-H*.14),(xsign*L*.92,-H*.56),
                     (xsign*L,-H*.74),(xsign*L,-H*.94),(xsign*L*.97,-H),
                     (xsign*L*.82,-H*.68),(xsign*L*.63,-H*.55),(xsign*L*.41,-H*.39),
                     (xsign*L*.18,-H*.24),(0,-W),(-xsign*W*.25,-W*.45),
                     (-xsign*W*.5,-W*.2),(-xsign*W*.35,W*.8),(0,W)]
                shp(pts,p.horn if near else p.horn_shade,True,1.45)
                line([(xsign*L*.09,-W*.15),(xsign*L*.27,-W*.15),(xsign*L*.52,-H*.12),(xsign*L*.73,-H*.39)],p.horn_shade if near else p.ink,1.2)
        horn(False)
        def E(near):
            with c.part('ear_near' if near else 'ear_far',key=('ear',near),at=A(-8,-10),degrees=angle+(ear if near else -ear)- (0 if near else 27)):
                shp([(3,-5),(-5,-9),(-17,-12),(-25,-7),(-25,1),(-18,9),(-10,8),(-3,7),(0,4),(3,-5)],p.coat if near else p.far)
                shp([(-3,-3),(-9,-7),(-18,-8),(-21,-4),(-21,1),(-15,4),(-9,4),(-6,3),(-4,0),(-3,-3)],p.muzzle_shade,False)
        E(False)
        # Mandible pivots behind cheek; no filled cavity between jaws.
        with c.part('jaw',key='jaw',at=A(3,6),degrees=angle+jaw):
            shp([(-5,-1),(4,2),(14,3),(28,4),(33,5),(31,12),(26,14),
                 (16,15),(7,14),(0,11),(-6,7),(-7,3),(-5,-1)],p.coat)
            shp([(18,6),(22,4),(28,4),(31,5),(32,8),(30,12),(25,13),(22,13),(20,11),(18,6)],p.muzzle,False)
        with c.part('head',key=('head',blink),at=at,degrees=angle):
            # Broad bovine poll, flat forehead, long nasal bridge and broad
            # soft muzzle. No canine-like pointed snout.
            shp([(-12,-15),(-4,-23),(7,-24),(15,-18),(20,-10),(20,-3),(25,3),
                (31,6),(37,5),(39,10),(41,17),(33,22),(23,20),
                (15,19),(13,14),(8,12),(0,11),(-8,15),(-15,7),
                (-19,0),(-18,-10),(-12,-15)],p.coat,True,1.8)
            if b.pattern=='holstein':
                shp([(-13,-14),(-4,-21),(3,-22),(9,-16),(12,-11),(11,-4),(7,-1),
                     (2,1),(2,8),(-3,10),(-12,11),(-15,5),(-15,-2),(-17,-7),(-14,-11),(-13,-14)],p.patch,False)
            elif b.pattern in ('blaze','red_pied'):
                shp([(6,-18),(10,-20),(13,-17),(15,-13),(17,-8),(15,-4),(19,-1),
                     (22,3),(23,6),(22,10),(20,8),(18,3),(15,1),(13,-3),(12,-8),(9,-12),(7,-15),(6,-17),(6,-18)],p.patch,False)
            shp([(23,6),(30,3),(37,5),(39,10),(41,15),(38,19),(33,21),
                 (25,21),(21,17),(21,13),(21,10),(22,8),(23,6)],p.muzzle,True,1.25)
            shp([(24,8),(27,6),(31,7),(35,8),(37,9),(36,11),(33,11),
                 (29,10),(25,11),(24,12),(23,11),(23,9),(24,8)],p.light,False)
            c.oval((34*scale,13*scale),2.7*scale,1.8*scale,p.muzzle_shade,p.ink,.8,-20)
            line([(23,18),(27,19),(32,19),(35,18)],p.muzzle_shade,1.25)
            # Rounded eye with a heavy brow, instead of a painted dot.
            if blink:
                line([(2,-6),(5,-3),(9,-3),(13,-6)],p.ink,1.5)
            else:
                c.oval((8*scale,-6*scale),4.6*scale,3.1*scale,'#a77c43',p.ink,1.0,-8)
                c.oval((9*scale,-6*scale),2.7*scale,2.0*scale,p.ink,None)
                c.disk((8.1*scale,-7.1*scale),.9*scale,'#fff2d9',None)
                line([(1,-10),(6,-12),(11,-11),(14,-8)],p.shade,2.0)
            line([(-5,3),(-3,8),(2,9),(6,7)],p.shade,1.3)
        E(True); horn(True)

    def render_frame(self,anim,i,n):
        b=self.b
        t=frame_phase(i,n,anim in LOOPS); w=math.tau*t
        c=PartScene(self,subpixel=True)
        bob=pitch=lean=neck=jaw=tail=ear=fold=0.; blink=False
        mass=b.mass
        low=0.
        # The variant's limb lengths determine the neutral joint height.
        y=self.GROUND-6-78*b.leg
        if anim=='idle':
            bob=.9*math.sin(w);neck=2*math.sin(w-.5);tail=5*math.sin(w-1.2);ear=5*math.sin(w*2);blink=i==5
        elif anim=='graze':
            low=track(t,[(0,0),(.20,1),(.75,1),(1,0)])
            neck=low*68; pitch=7*low; jaw=low*(5+4*math.sin(w*4));tail=8*math.sin(w);ear=5*math.sin(w*2)
            lean=5*low;bob=(5+8*max(0.,b.mass-1))*low
        elif anim in ('walk','run'):
            run=anim=='run';bob=(5 if run else 2)/mass*math.sin(w*2)
            pitch=(4 if run else 1.8)*math.sin(w)/mass;neck=3*math.sin(w-.65)
            tail=(22 if run else 5)+8*math.sin(w-.8)
        elif anim=='notice':
            k=math.sin(math.pi*t);neck=-20*k;lean=-4*k;ear=-12*k;tail=-10*k
        elif anim=='windup':
            k=track(t,[(0,0),(.38,1),(1,1)]);bob=6*k;pitch=6*k;lean=-12*k
            neck=29*k;tail=23*k;ear=-20*k
        elif anim=='attack_side':
            # Compression -> rear push-off -> low horn drive -> planted toss
            # -> shoulder compression -> return to stable support.
            lean=track(t,[(0,-12),(.22,2),(.44,25),(.66,24),(.84,8),(1,0)])
            bob=track(t,[(0,6),(.22,-8),(.44,-6),(.66,-3),(.84,7),(1,0)])
            pitch=track(t,[(0,6),(.22,1),(.44,4),(.66,-8),(.84,4),(1,0)])
            neck=track(t,[(0,29),(.27,26),(.44,15),(.66,-31),(.84,-6),(1,0)])
            tail=track(t,[(0,23),(.44,38),(1,0)]);ear=-18
        elif anim=='hit':
            k=math.sin(math.pi*t);lean=-9*k;neck=-22*k;pitch=-5*k;blink=k>.4
        elif anim in ('death','death_idle'):
            fold=track(t,[(0,0),(.36,.35),(.8,1),(1,1)]) if anim=='death' else 1.
            bob=(78*b.leg-40)*fold; pitch=9*fold;neck=38*fold;tail=-14*fold;blink=fold>.4
        origin=(174+lean,y+bob)
        def B(v):return add(origin,rot(v,pitch))
        roots={'far_hind':(-b.hip+6,-1),'near_hind':(-b.hip,1),
               'far_fore':(b.shoulder-9,-3),'near_fore':(b.shoulder+1,-2)}
        rest={'far_hind':174-b.hip+14,'near_hind':174-b.hip-7,
              'far_fore':174+b.shoulder-16,'near_fore':174+b.shoulder+8}
        self.tail(c,B((-b.hip-9,-b.rump+10)),pitch+tail)
        def L(name):
            fore=name.endswith('fore');near=name.startswith('near');root=B(roots[name]);angle=0.
            gx,gy=rest[name],self.GROUND-6-(0 if near else 4)
            if anim in ('walk','run'):
                run=anim=='run';phases=GALLOP_PHASES if run else WALK_PHASES
                gx,lift,angle=sample_step(t+phases[name],gx,(24 if run else 15)*b.leg,
                    (24 if run else 11)*b.leg,stance=.49 if run else .76,pitch_per_lift=-1.0)
                gy-=lift
            elif anim=='graze':
                if fore: gx+=(10 if near else -7)*low
            elif anim=='windup':
                gx+=(-6 if not fore else 0)
                if fore and near:
                    k=math.sin(math.pi*t);gx+=13*k;gy-=19*k;angle=-32*k
            elif anim=='attack_side':
                # Per-leg authored support paths, relative to neutral foot x.
                # The far rear pushes first, the near rear follows, then the
                # forefeet absorb the weight of the toss at the apex.
                offsets={
                    'far_hind': [(0,-5,0),(.22,-25,0),(.44,1,21),(.66,12,0),(.85,5,0),(1,0,0)],
                    'near_hind':[(0,7,0),(.22,-18,0),(.44,-16,0),(.66,15,18),(.85,7,0),(1,0,0)],
                    'far_fore': [(0,-4,0),(.22,19,24),(.44,30,0),(.66,23,0),(.85,9,8),(1,0,0)],
                    'near_fore':[(0,-7,0),(.22,10,18),(.44,43,0),(.66,30,0),(.85,12,0),(1,0,0)],
                }[name]
                gx+=track(t,[(a,x) for a,x,_ in offsets]);lift=track(t,[(a,h) for a,_,h in offsets]);gy-=lift;angle=-lift
            elif fold:
                gx+=(29 if fore else -29)*fold;gy-=3*fold;angle=(-26 if fore else 24)*fold
            self.leg(c,name,root,(gx,gy),angle,near,fore)
        L('far_hind');L('far_fore')
        self.udder(c,B((-b.hip+24,b.belly-4)),pitch)
        self.torso(c,origin,pitch)
        L('near_hind');L('near_fore')
        angle=pitch+neck
        head=self.neck(c,B((b.shoulder-1,-b.withers+16)),angle,reach=low*(10+27*max(0.,b.mass-1)))
        # Head turns independently: grazing lowers the muzzle; on a charge
        # it follows the neck, but a horn toss can extend the poll upward.
        ha=angle+ (12 if anim=='graze' else 3 if anim=='attack_side' else -5)
        self.head(c,head,ha,jaw,blink,ear)
        return c.finish(ground_lock=anim in ('death','death_idle'))

    def render(self,out_dir,**opts):
        del opts
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
        transform={}
        parents={k:v for k,v in PARENTS.items() if (k!='udder' or self.b.sex=='cow') and (self.b.horn>0 or not k.startswith('horn_'))}
        sheet=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,
            out_dir=out_dir,frame_size=self.FRAME_SIZE,auto_crop=False,
            actor_metadata=self.ACTOR_METADATA,body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
            animation_key_map={name:name for name,_,_ in self.ROWS},pose_bodies='authored',
            sits_on_ground=True,parts=True,frame_transform_out=transform,track_parents=parents,tween_rows=TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,sheet,transform,out_dir,
            track_parents=parents,tween_rows=TWEENS)
        return [sheet[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if sheet.get(k)]+list(parts.values())


ART = {name:CattleArt(breed) for name,breed in BREEDS.items()}
TARGETS = {name:{'render':art.render,'actor_metadata':art.ACTOR_METADATA} for name,art in ART.items()}
