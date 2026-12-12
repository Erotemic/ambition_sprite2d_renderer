"""Suid anatomy, with independent proportions, ornaments and gait profiles.

Cattle supply the cloven-hoof painter; the established quadruped solver and
limb painter supply articulated parts. The warty pig supplies the original
coat, crest, muzzle stripe and facial wart pattern. Do not scale the whole
animal to change its anatomy. Each profile specifies the landmarks in local
sprite units. All ground travel belongs to the game.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring.part_scene import PartScene, reflect
from ...authoring.rig import add, rotate_point as rot, frame_phase, smooth_track as track
from ...authoring.surface_gait import sample_step
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box
from ...rigbuild.quadruped import WALK_PHASES, GALLOP_PHASES
from ._quadruped_contours import articulated, sweep
from ._rat_parts import limb_segment
from ._cloven_hoof import hoof
from . import _art_cast_kit as K

ROWS = K.ENEMY_ROWS + [('turnaround',5,80),('run',12,65),('root',10,110)]
LOOPS = {'idle','walk','run','root','windup'}
TWEENS = ['idle','walk','run','root','windup','attack_side']
HOOK_FRAMES = 17
HOOK_CONTACT = (7, 8)


@dataclass(frozen=True)
class Coat:
    base: str
    light: str
    shade: str
    far: str
    crest: str
    snout: str
    stripe: str
    ink: str


@dataclass(frozen=True)
class Suid:
    name: str
    display: str
    coat: Coat
    hip: float
    shoulder: float
    rump: float
    withers: float
    belly: float
    leg: float
    face: float
    skull: float
    ear: float
    crest: float
    tusk: float
    wart: float
    tail: float
    stripe: bool
    stride: float
    lift: float
    stance: float
    description: str
    mane: float = 0.
    body_style: str = 'barrel'
    limb_bulk: float = 1.
    front_skull_width: float = 25.
    upper_tusk: bool = False
    lower_tusk_ratio: float = 1.
    cheek_beard: bool = False
    kneel: bool = False
    run_tail: float = -12.
    walk_style: str = 'walk'
    attack_toss: float = 11.
    # Widths and landmarks in the body frame, independent of side length.
    chest_width: float = 30.
    rump_width: float = 25.
    muzzle_width: float = 12.
    muzzle_drop: float = 19.
    jowl_width: float = 24.
    ear_spread: float = 24.
    brow: float = 1.
    tusk_hook: bool = False


WARTY = Suid('sulawesi_warty_pig','Sulawesi Warty Pig',
    Coat('#584c46','#827165','#3e3432','#493d39','#302724','#a47e72','#beac88','#2d2524'),
    61,44,30,36,30,.84,49,24,.84,13,12,1.,22,True,12,9,.61,
    'A stocky dark Sulawesi pig with three pairs of facial warts, a pale muzzle stripe and stiff crest.',walk_style='trot',attack_toss=5.,
    chest_width=29.,rump_width=26.,muzzle_width=12.,muzzle_drop=18.,jowl_width=25.,ear_spread=23.,brow=.7,
    tusk_hook=True)
BOAR = Suid('wild_boar','Wild Boar',
    Coat('#604c3c','#9a7854','#42362e','#4b3a31','#382c25','#977668','#c9ac88','#2c2522'),
    66,48,27,48,29,1.02,57,29,1.0,20,22,0.,28,False,15,12,.65,
    'A powerful wild boar with a high shoulder, wedge-shaped head and coarse bristles.',mane=7.,body_style='high_shoulder',limb_bulk=1.24,attack_toss=19.,
    front_skull_width=31.,chest_width=38.,rump_width=29.,muzzle_width=11.,muzzle_drop=21.,jowl_width=29.,ear_spread=25.,brow=1.6)
WARTHOG = Suid('warthog','Warthog',
    Coat('#88766a','#ac9682','#635349','#6d5b50','#4d3c32','#b59b89','#c4ac92','#40332d'),
    51,42,20,29,20,1.24,66,25,.92,8,36,1.55,41,False,19,14,.70,
    'A long-legged warthog with cheek pads, long broad snout, large upward-curving tusks and a tufted tail.',mane=13.,body_style='lean',limb_bulk=.86,front_skull_width=28.,upper_tusk=True,
    lower_tusk_ratio=.40,cheek_beard=True,kneel=True,run_tail=154.,attack_toss=14.,
    chest_width=25.,rump_width=21.,muzzle_width=16.,muzzle_drop=29.,jowl_width=31.,ear_spread=27.,brow=.9)


def mix_color(a,b,t):
    """Blend two hexadecimal coat colors for a small cel-shading step."""
    return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in (1,3,5))


def shape(c, pts, col, edge=None, width=1.7):
    c.poly(catmull_rom_path(pts,steps=8),col,edge,width)


def line(c,pts,col,width=1.3):
    c.line(catmull_rom_path(pts,closed=False,steps=8),col,width)


@dataclass
class Pose:
    origin: tuple[float,float]
    tilt: float=0.
    nod: float=0.
    bristle: float=0.
    ears: float=0.
    tail: float=0.
    blink: bool=False
    gape: float=0.
    fold: float=0.
    root: float=0.
    phase: float=0.
    action: str='idle'
    impact: bool=False


class PigArt:
    FRAME_SIZE=(352,224)
    GROUND=202.
    CENTER=156.
    ROWS=ROWS
    TWEENS=TWEENS

    def __init__(self, species, metadata=None):
        self.b=species
        self.p=species.coat
        self.TARGET_NAME=species.name
        if species.tusk_hook:
            self.ROWS=[('attack_side',HOOK_FRAMES,80) if row=='attack_side' else (row,count,ms)
                       for row,count,ms in ROWS if row!='windup']
            self.TWEENS=[row for row in TWEENS if row!='windup']
        y=self.neutral_y
        self.BODY_BOX=(round(self.CENTER-max(species.hip+12,species.shoulder+14)),round(y-species.withers),
                       round(self.CENTER+max(species.hip+12,species.shoulder+14)),round(self.GROUND+1))
        self.ACTOR_METADATA=metadata if metadata is not None else K.enemy_metadata(
            species.name,species.display,'Quadruped','Medium','Medium','Walk',
            ['animal','pig','beast','charge','tusks','cloven_hooves'],species.description)
        if metadata is None:
            self.ACTOR_METADATA['tags']=['enemy','history','animal']
        self.ACTOR_METADATA['animation_bindings']['locomotion.turnaround']={'animation':'turnaround','events':[]}
        self.ACTOR_METADATA['animation_bindings']['locomotion.run']={'animation':'run','events':[]}

    @property
    def neutral_y(self):
        return self.GROUND-6-70*self.b.leg

    def pose(self,anim,i,n):
        b=self.b;t=frame_phase(i,n,anim in LOOPS);w=math.tau*t
        p=Pose((self.CENTER,self.neutral_y),phase=t,action=anim)
        dx=dy=0.
        if anim=='idle':
            p.nod=6+3*math.sin(w);p.tail=10*math.sin(w);p.ears=5*math.sin(2*w);p.blink=i==3
        elif anim=='root':
            p.root=track(t,[(0,0),(.25,1),(.75,1),(1,0)])
            p.nod=61*p.root+3*math.sin(3*w)*p.root;p.tilt=8*p.root;dy=15*p.root
            p.tail=9*math.sin(w);p.gape=4*p.root
            # Warthogs kneel on their forelimbs when they feed.
            if b.kneel:dy+=7*p.root;p.tilt+=7*p.root;p.nod-=14*p.root
        elif anim in ('walk','run'):
            run=anim=='run';dy=(6 if run else 2)+ (2.0 if run else .8)*math.sin(w*2)
            p.tilt=(3.5 if run else 1.4)*math.sin(w);p.nod=7+3*math.sin(w)
            p.tail=b.run_tail if run else 8*math.sin(w)
            p.bristle=.5 if run else .1
        elif anim=='notice':
            k=math.sin(math.pi*t);p.nod=-17*k;p.bristle=k;p.ears=17*k;p.tail=-10*k
        elif anim=='windup':
            p.nod=21;p.tilt=5;dx=-7;dy=3;p.bristle=1;p.ears=-15
        elif anim=='attack_side' and b.tusk_hook:
            load=track(i,[(0,0),(3,1),(5,1),(7,0)])
            lift=track(i,[(6,0),(7,.65),(8,1),(11,.36),(15,0)])
            drive=track(i,[(5,0),(7,1),(9,.76),(12,0)])
            dx=-6*load+10*drive
            dy=3.5*load+3.3*lift
            p.nod=6+28*load-28*lift
            p.tilt=5*load-5*lift
            p.bristle=load+.55*drive
            p.ears=-17*load+5*lift
            p.tail=-12*drive
            p.gape=8*drive
            p.impact=i in HOOK_CONTACT
            if i<5:
                p.action='windup'
                p.phase=track(i,[(0,0),(3,.25),(5,.5)])
            elif i<9:
                p.phase=(i-5)*.17
            else:
                p.action='idle'
        elif anim=='attack_side':
            dx=track(t,[(0,-7),(.2,0),(.4,12),(.6,16),(.8,8),(1,0)])
            p.nod=track(t,[(0,21),(.2,24),(.4,19),(.6,-b.attack_toss),(.8,2),(1,6)])
            p.tilt=track(t,[(0,5),(.2,1),(.4,4),(.6,-5),(1,0)])
            dy=7 if i in (1,2,3) else 4
            p.bristle=1;p.ears=-14;p.gape=10 if i==3 else 0;p.impact=i==3
        elif anim=='hit':
            k=math.sin(math.pi*(i+1)/(n+1));dx=-8*k;p.nod=-18*k;p.gape=15*k;p.blink=True
        elif anim=='death':
            p.fold=track(t,[(0,0),(.4,.5),(.85,1),(1,1)])
            dy=(67*b.leg-b.belly-10)*p.fold;p.tilt=6*p.fold;p.nod=13*p.fold;p.blink=p.fold>.35
        p.origin=add(p.origin,(dx,dy));return p

    def leg_layout(self,view):
        b=self.b
        if view=='side':
            return [('far_hind',-b.hip+10,-4,-b.hip+19,-6),('far_fore',b.shoulder-12,-4,b.shoulder-15,-6),
                    ('near_hind',-b.hip+4,0,-b.hip-1,0),('near_fore',b.shoulder-1,0,b.shoulder+4,0)]
        if view=='quarter':
            # Near feet are on the visible flank, and the far feet are
            # displaced toward the snout and the rear ground-depth row.
            h,s,c,r=b.hip,b.shoulder,b.chest_width,b.rump_width
            return [('far_hind',-h*.65+r*.47,-10,-h*.68+r*.55,-13),
                    ('far_fore',s*.57+c*.56,-9,s*.61+c*.61,-9),
                    ('near_hind',-h*.65-r*.39,0,-h*.67-r*.50,-1),
                    ('near_fore',s*.57-c*.55,0,s*.60-c*.68,0)]
        c,r=b.chest_width,b.rump_width
        return [('far_hind',r*.53,-15,r*.62,-16),('near_hind',-r*.53,-15,-r*.62,-16),
                ('far_fore',c*.69,0,c*.77,0),('near_fore',-c*.69,0,-c*.77,0)]

    def leg_geometry(self,p,spec,view):
        name,x,y,fx,depth=spec;b=self.b
        near=name.startswith('near');fore=name.endswith('fore')
        root=add(p.origin,rot((x,y),p.tilt));gx=self.CENTER+fx;gy=self.GROUND-6+depth
        angle=0.
        if p.action in ('walk','run','attack_side'):
            run=p.action!='walk';phases=GALLOP_PHASES if run else (
                {'near_hind':.5,'far_fore':.5,'far_hind':0.,'near_fore':0.} if b.walk_style=='trot' else WALK_PHASES)
            gx,lift,angle=sample_step(p.phase*(1.35 if p.action=='attack_side' else 1)+phases[name],gx,
                b.stride*(1.35 if run else 1),b.lift*(1.25 if run else 1),stance=.52 if run else b.stance,pitch_per_lift=-.65)
            gy-=lift
            if p.action=='attack_side':gx+=p.origin[0]-self.CENTER
        elif p.action=='windup' and fore and near:
            k=abs(math.sin(math.tau*p.phase));gx+=8*k;gy-=12*k;angle=-10*k
        elif p.action=='root':
            gx+=(9 if fore else -5)*p.root
        elif p.fold:
            gx+=(17 if fore else -18)*p.fold;angle=(-12 if fore else 12)*p.fold
        # The fixed joint lengths stay the same during each view's motion.
        L=b.leg;lengths=(30*L,31*L) if fore else (32*L,29*L)
        distal=(1*L,12*L) if fore else (4*L,12*L)
        goal=(gx,gy)
        bend=(-1 if fore else 1) if view!='front' else (-1 if fx<0 else 1)
        if view=='front':
            distal=(0,12*L)
            lengths=(29.4*L,29.5*L) if fore else (30.5*L,29.4*L)
        joint,ankle,foot=articulated(root,goal,lengths,distal,bend,angle)
        return root,joint,ankle,foot,goal,angle,lengths

    def leg(self,c,p,spec,view):
        name=spec[0];b=self.b;q=self.p;near=name.startswith('near');fore=name.endswith('fore')
        root,joint,ankle,foot,goal,angle,_=self.leg_geometry(p,spec,view)
        L=b.leg;lit=fore if view=='front' else near
        col=q.base if lit else q.far
        hi=mix_color(q.base,q.light,.62) if lit else mix_color(q.far,q.shade,.45)
        # Broad thigh and upper arm, a taper to the pastern.
        a=(12.4 if fore else 16.0)*L*b.limb_bulk
        w=(7.1 if fore else 8.2)*L*b.limb_bulk;r=4.5*L
        if not near and view=='quarter':a*=.84;w*=.88;r*=.93
        self.upper_limb(c,name+'_upper',root,joint,a,w,col,hi,q.ink,lit,fore)
        limb_segment(c,name+'_lower',joint,ankle,w,r,col,hi,q.ink,parent=name+'_upper')
        limb_segment(c,name+'_pastern',ankle,foot,r,3.8*L,col,hi,q.ink,parent=name+'_lower')
        hoof(c,name+'_hoof',foot,angle,(.96 if view=='front' else .91)*L,lit,fore,q.crest,q.shade,q.ink,height=.85,view=view,parent=name+'_pastern')

    def upper_limb(self,c,name,root,joint,ra,rb,col,hi,edge,visible,fore):
        """Round the proximal muscle into the torso; use the shared taper below."""
        # Far limbs are occluded by the torso, so retain the common painter.
        if not visible:
            limb_segment(c,name,root,joint,ra,rb,col,hi,edge,parent='torso')
            return
        dx=joint[0]-root[0];dy=joint[1]-root[1]
        length=max(.5,math.hypot(dx,dy));L=max(4,4*round(length/4))
        angle=math.degrees(math.atan2(-dx,dy))
        # The rounded proximal contour follows the bone. It is part of the
        # upper segment, not a separately outlined shoulder disc.
        crown=ra*(.82 if fore else .98)
        pts=[(-ra*.75,-crown*.40),(-ra*.36,-crown*.94),(ra*.35,-crown),
             (ra*.81,-crown*.48),(ra*.94,L*.19),(ra*.62,L*.56),
             (rb*.78,L+rb*.42),(-rb*.78,L+rb*.42),
             (-ra*.62,L*.55),(-ra*.97,L*.14)]
        with c.part(name,at=root,degrees=angle,scale_y=length/L,parent='torso',
                    key=('suid_proximal',round(ra,3),round(rb,3),L,col,fore)):
            shape(c,pts,col)
            # The proximal crown is intentionally uninked where it joins
            # the same-colored torso. Ink the two exposed limb contours.
            line(c,pts[3:7],edge,1.15)
            line(c,pts[7:]+[pts[0]],edge,1.15)
            line(c,[(-ra*.50,-crown*.10),(-ra*.51,L*.20),(-rb*.54,L*.69)],hi,.95)

    def torso(self,c,p,view):
        b=self.b;q=self.p;h,s,r,w,d=b.hip,b.shoulder,b.rump,b.withers,b.belly
        cw,rw=b.chest_width,b.rump_width
        with c.part('torso',at=p.origin,degrees=p.tilt,key=('torso_v2',view,round(p.bristle,2))):
            if view=='side':
                # A broad rib cage flows into the neck and hindquarter.
                pts=[(-h-12,-3),(-h-8,-r*.66),(-h+7,-r),(-h*.32,-r-3),
                     (s*.31,-w+4),(s*.74,-w),(s+12,-w*.78),(s+20,-9),
                     (s+10,d*.59),(s*.52,d*.95),(s*.12,d),(-h*.40,d+1),(-h*.83,d*.62)]
                if b.body_style=='lean':
                    pts=[(-h-8,-4),(-h-5,-r*.67),(-h+8,-r),(-h*.25,-r-4),(s*.34,-w+1),
                         (s*.78,-w),(s+11,-w*.66),(s+19,-8),(s+7,d*.80),
                         (s*.20,d),(-h*.43,d-7),(-h*.89,d*.48)]
                elif b.body_style=='high_shoulder':
                    pts=[(-h-12,-4),(-h-6,-r*.83),(-h+9,-r),(-h*.33,-r-4),
                         (s*.22,-w+5),(s*.76,-w),(s+17,-w*.75),(s+26,-5),
                         (s+13,d*.73),(s*.32,d+5),(-h*.42,d),(-h*.90,d*.56)]
                back=[(-h+5,-r),(-h*.45,-r-3),(0,-(r+w)*.5),(s*.48,-w+2),(s*.85,-w)]
                shade=[(-h-6,6),(-h*.66,d*.49),(-h*.20,d*.69),(s*.38,d*.58),(s+12,-1),
                       (s+10,d*.58),(s*.52,d*.93),(s*.12,d-1),(-h*.4,d),(-h*.83,d*.61)]
                light=[(-h*.90,-r*.45),(-h*.65,-r*.82),(-h*.25,-r*.85),(s*.18,-w*.80),
                       (s*.58,-w*.88),(s*.89,-w*.64),(s*.53,-w*.47),(s*.06,-r*.46),(-h*.48,-r*.35)]
                shoulder=[(s*.18,-w*.55),(s*.52,-w*.42),(s*.67,-6),(s*.55,d*.62)]
                haunch=[(-h*.69,-r*.45),(-h*.80,-5),(-h*.68,d*.39)]
            elif view=='quarter':
                # The withers and rump recede to the left. The chest
                # occupies a wider, lower plane on the right.
                x=s*.55;rear=-h*.67; a=cw*.75; z=rw*.65
                pts=[(rear-z,-6),(rear-z*.82,-r*.72),(rear-z*.05,-r-5),
                     (rear+z*.95,-r-5),(x-a*.58,-w-3),(x+a*.21,-w+1),
                     (x+a*.84,-w*.56),(x+a,-4),(x+a*.66,d*.68),
                     (x+a*.08,d+3),(x-a*.73,d*.88),(rear+z*.20,d*.68),(rear-z*.62,d*.36)]
                back=[(rear-z*.14,-r-5),(rear+z*.7,-r-6),(x-a*.50,-w-3),(x+a*.10,-w)]
                shade=[(rear-z*.85,5),(rear+z*.12,d*.50),(x-a*.54,d*.60),(x+a*.45,d*.12),
                       (x+a*.90,-5),(x+a*.62,d*.66),(x+a*.08,d+2),(x-a*.73,d*.83),(rear+z*.20,d*.66),(rear-z*.59,d*.34)]
                light=[(rear-z*.76,-r*.46),(rear-z*.13,-r*.85),(rear+z*.68,-r*.85),
                       (x-a*.44,-w*.82),(x+a*.23,-w*.72),(x+a*.52,-w*.37),
                       (x-a*.14,-w*.46),(rear+z*.10,-r*.39)]
                shoulder=[(x-a*.50,-w*.64),(x-a*.35,-w*.39),(x-a*.41,-6),(x-a*.54,d*.67)]
                haunch=[(rear+z*.20,-r*.54),(rear-z*.10,-4),(rear+z*.02,d*.37)]
            else:
                a=cw;z=rw
                pts=[(-a*.91,-12),(-a*.88,-w*.61),(-a*.53,-w*.93),(-a*.16,-w),
                     (a*.16,-w),(a*.53,-w*.93),(a*.88,-w*.61),(a*.91,-12),
                     (a*.89,7),(a*.75,d*.69),(a*.37,d*.93),(0,d+2),
                     (-a*.37,d*.93),(-a*.75,d*.69),(-a*.89,7)]
                back=[(-a*.18,-w+1),(0,-w-2),(a*.18,-w+1)]
                shade=[(-a*.86,7),(-a*.42,d*.49),(0,d*.63),(a*.42,d*.49),(a*.86,7),
                       (a*.74,d*.66),(a*.37,d*.91),(0,d),( -a*.37,d*.91),(-a*.74,d*.66)]
                light=[(-a*.80,-w*.44),(-a*.53,-w*.81),(0,-w*.91),(a*.53,-w*.81),
                       (a*.80,-w*.44),(a*.45,-w*.36),(0,-w*.43),(-a*.45,-w*.36)]
                shoulder=[];haunch=[]
            shape(c,pts,q.base,q.ink,2.)
            shape(c,shade,q.shade)
            # Broad cel highlights are blended with the base. The outline
            # remains a single mass instead of padded shoulder plates.
            shape(c,light,mix_color(q.base,q.light,.48))
            if view!='front':
                line(c,shoulder,q.shade,1.5);line(c,haunch,q.shade,1.35)
                # Thin, tapered hairs follow the curved topline. Use
                # staggered clumps instead of a row of square spikes.
                knots=catmull_rom_path(back,closed=False,steps=5)
                self.bristles(c,knots,p,crest=True)
                # Sparse hair strokes, staggered along the flank.
                x0=-h*.70 if view=='side' else rear-z*.24
                x1=s*.40 if view=='side' else x-a*.58
                for i in range(18):
                    f=(i%9)/8;xx=x0+(x1-x0)*f+3*(i//9);yy=-r*.58+(i//9)*r*.33+math.sin(i*2.31)*3.5
                    c.line([(xx-2,yy-1.1),(xx+2.5,yy+1.8)],
                           mix_color(q.base,q.light,.52) if i%4==0 else mix_color(q.base,q.shade,.63),.83)
                if b.mane:
                    # The mane follows the shoulder, not a second panel.
                    for i in range(5):
                        xx=(s*.22 if view=='side' else x-a*.2)+i*3
                        yy=-w*.64+i*.9
                        line(c,[(xx-5,yy-3),(xx,yy),(xx+3,yy+6)],q.crest,1.1)
            else:
                for sign in (-1,1):
                    line(c,[(sign*a*.71,-w*.52),(sign*a*.63,-3),(sign*a*.59,d*.65)],q.shade,1.25)

    def bristles(self,c,knots,p,crest=False):
        b=self.b;q=self.p
        for i,(x,y) in enumerate(knots):
            frac=i/max(1,len(knots)-1)
            height=(b.crest*(.26+.74*frac)+b.mane*.33)*(1+.28*p.bristle)
            height*=.78+.24*math.sin(i*2.41)+.12*(i%3)
            if not crest:height*=.55
            width=4.7 if crest else 3.3
            c.poly([(x-width,y+3),(x-width*.74,y-height*.47),
                    (x-width*1.05,y-height),(x+width*.23,y-height*.42),(x+width,y+3)],q.crest,None)
            if i%4==1 and height>7:
                c.line([(x-width*.46,y-height*.55),(x+.4,y-1)],mix_color(q.crest,q.base,.36),.7)

    def tail(self,c,p,view):
        b=self.b;q=self.p
        if view=='front':return
        at=add(p.origin,rot((-b.hip*(1 if view=='side' else .73)-6,-b.rump*.48),p.tilt))
        with c.part('tail',at=at,degrees=p.tilt+p.tail,parent='torso',key=('tail',view)):
            L=b.tail
            pts=[(0,0),(-9,L*.30),(-10,L*.63),(-6,L)]
            c.poly(sweep(pts,[3,2.3,1.5,1.1]),q.base,q.ink,1.1)
            size=1. if b.tail<35 else .77
            shape(c,[(-6+size*x,L+size*y) for x,y in [(-3,-4),(2,-4),(4,3),(1,10),(-4,5)]],q.crest,q.ink,1.)

    def ear(self,c,at,angle,view,near):
        b=self.b;q=self.p
        scale=b.ear*(1 if near or view=='front' else .78)
        # Forward-facing ears spread outward, not inward across the brow.
        if view=='front':sign=-1 if near else 1
        elif view=='quarter':sign=1 if not near else -1
        else:sign=-1
        w=11*scale;h=(29 if b.body_style=='lean' else 25)*scale
        def E(x,y):return (sign*x,y)
        with c.part('ear_near' if near else 'ear_far',at=at,degrees=angle,parent='head',key=('ear_v2',view,near)):
            col=q.base if near or view=='front' else q.far
            shape(c,[E(-w*.58,6),E(-w*.72,-h*.28),E(-w*.36,-h*.64),E(w*.86,-h),
                     E(w*1.08,-h*.68),E(w*.85,-h*.25),E(w*.44,5)],col,q.ink,1.55)
            shape(c,[E(-w*.32,-1),E(-w*.34,-h*.35),E(w*.69,-h*.78),
                     E(w*.74,-h*.40),E(w*.24,-2)],q.shade)
            line(c,[E(w*.48,-h*.62),E(w*.14,-h*.32),E(-w*.1,1)],q.light,1.05)

    def tusk(self,c,at,angle,view,near,upper=False):
        b=self.b;q=self.p
        scale=1 if near or view=='front' else .83
        L=b.tusk*scale*(1 if upper else b.lower_tusk_ratio)
        name=('upper_tusk_' if upper else 'tusk_')+('near' if near else 'far')
        if view=='front':
            sign=-1 if near else 1
            # The upper warthog tusk grows outward then curves upward.
            reach=.82 if upper else .52
            pts=[(0,0),(sign*L*reach*.46,L*.08),(sign*L*reach*.94,-L*.12),
                 (sign*L*reach,-L*.57),(sign*L*reach*.72,-L*.91)]
        elif view=='quarter':
            # Near tusk projects outward toward the visible cheek. The
            # opposite tusk is foreshortened and emerges beyond the muzzle.
            sign=-1 if near else 1
            reach=(.60 if upper else .35) if near else (.78 if upper else .57)
            pts=[(0,0),(sign*L*reach*.50,L*.12),(sign*L*reach*.94,-L*.03),
                 (sign*L*reach,-L*.48),(sign*L*reach*.70,-L*.90)]
        else:
            pts=[(0,0),(L*.30,L*.13),(L*.70,-L*.04),(L*.93,-L*.53),(L*.90,-L*.91)]
            if upper:pts=[(0,0),(L*.35,L*.16),(L*.73,-L*.02),(L*.95,-L*.44),(L*.79,-L*.91)]
        with c.part(name,at=at,degrees=angle,parent='head' if upper else 'jaw',key=('tusk_v2',view,near,upper)):
            col='#f1e1bd' if near or view=='front' else '#c8b895'
            c.poly(sweep(pts,[L*.14,L*.13,L*.09,L*.045,.28]),col,q.ink,1.15)
            line(c,pts[:-1],'#d3bd94',.9)

    def head_landmarks(self,view):
        """Projected skull landmarks for the independent muzzle/cheek planes.

        Near is the visible left cheek in the right-facing quarter view.
        The muzzle is at the end of a continuous taper, not a detached disk.
        """
        b=self.b;L=b.face;S=b.skull;W=b.front_skull_width;J=b.jowl_width;M=b.muzzle_width;D=b.muzzle_drop
        if view=='side':
            nx=L*.91;ny=5.;rx=5.7;ry=9.4 if b.upper_tusk else 8.3
            return dict(nose=(nx,ny,rx,ry),eyes=[(L*.13,-S*.35,False)],
                ears=((-14,-S*.75),(-2,-S*.86)),
                outline=[(-24,-S*.30),(-21,-S*.78),(-5,-S),(L*.23,-S*.85),
                         (L*.50,-S*.47),(nx-4,ny-ry*.89),(nx+2,ny-ry*.65),
                         (nx+2,ny+ry*.62),(nx-6,ny+ry*.89),(L*.45,19),(L*.04,S*.83),(-19,S*.62)],
                jaw=[(-13,3),(L*.22,7),(nx-1,ny+3),(nx-2,ny+ry*.78),
                     (L*.52,20),(L*.09,S*.88),(-15,17)],
                bridge=[(-12,-S*.64),(-3,-S*.84),(L*.21,-S*.71),(L*.47,-S*.39),
                        (nx-5,ny-ry*.65),(nx-10,ny-ry*.21),(L*.35,-S*.15),(-8,-S*.16)],
                cheek=[(-20,-S*.20),(-9,1),(L*.10,5),(L*.41,11),(L*.30,19),(0,S*.73),(-18,S*.57)],
                mouth=[(-9,14),(L*.29,17),(L*.61,11),(nx-2,ny+ry*.54)],
                stripe=[(-6,1),(L*.21,3),(nx-5,ny-4),(nx-4,ny+3),(L*.34,12),(L*.10,10)],
                tusks=((L*.70,ny+ry*.55),(L*.56,ny+ry*.80)),
                warts=[(L*.03,-1,4.0),(L*.55,-4,3.4),(L*.29,12,5.4)],
                crest=[(-13,-S*.91),(-4,-S),(7,-S*.96),(L*.28,-S*.80)])
        if view=='quarter':
            nx=L*.58;ny=D*.68;rx=M*.82;ry=8.6
            # The near eye sits on the broad cheek plane, farther from
            # the nasal rim than the smaller opposite eye.
            return dict(nose=(nx,ny,rx,ry),eyes=[(W*.66,-S*.43,True),(-W*.48,-S*.34,False)],
                ears=((-W*.79,-S*.73),(W*.52,-S*.92)),
                outline=[(-J*.99,-S*.16),(-W*.86,-S*.71),(-W*.32,-S),
                         (W*.24,-S*.96),(W*.72,-S*.65),(nx+rx*.46,ny-ry*1.05),
                         (nx+rx*.85,ny-ry*.61),(nx+rx*.76,ny+ry*.57),
                         (nx-rx*.18,ny+ry*.94),(W*.23,ny+9),(-J*.29,S*.81),(-J*.87,S*.51)],
                jaw=[(-J*.79,5),(-J*.27,8),(nx-rx*.12,ny+2),(nx+rx*.72,ny+4),
                     (nx+rx*.26,ny+ry*.91),(W*.13,ny+12),(-J*.42,S*.91),(-J*.87,S*.49)],
                bridge=[(-W*.18,-S*.80),(W*.21,-S*.83),(W*.56,-S*.54),(nx+rx*.42,ny-ry*.76),
                        (nx-rx*.22,ny-ry*.43),(W*.04,-S*.14),(-W*.30,-S*.29)],
                cheek=[(-J*.85,-S*.19),(-W*.29,-S*.05),(nx-rx*.74,ny-3),
                       (nx-rx*.53,ny+ry*.67),(-J*.19,S*.76),(-J*.77,S*.47)],
                mouth=[(-J*.65,S*.42),(-J*.16,S*.65),(nx-rx*.36,ny+ry*.66),(nx+rx*.58,ny+ry*.50)],
                stripe=[(-J*.75,1),(-J*.35,3),(nx-rx*.53,ny-4),(nx-rx*.50,ny+2),
                        (-J*.10,S*.55),(-J*.64,S*.40)],
                tusks=((nx+rx*.57,ny+ry*.44),(nx-rx*.84,ny+ry*.64)),
                warts=[(-W*.66,0,4.1),(nx-rx*.77,ny-7,3.7),(-J*.40,S*.49,6.0)],
                crest=[(-W*.63,-S*.81),(-W*.30,-S),(W*.05,-S*.99),(W*.36,-S*.87)])
        nx=0.;ny=D;rx=M;ry=8.5
        # The skull and jowl are wide above a narrow tapering muzzle.
        return dict(nose=(nx,ny,rx,ry),eyes=[(W*.67,-S*.34,False),(-W*.67,-S*.34,False)],
            ears=((-b.ear_spread,-S*.73),(b.ear_spread,-S*.73)),
            outline=[(-J,-S*.05),(-W*.90,-S*.53),(-W*.56,-S*.92),(-W*.15,-S),
                     (W*.15,-S),(W*.56,-S*.92),(W*.90,-S*.53),(J,-S*.05),
                     (J*.87,S*.43),(rx*1.18,ny+3),(rx*.60,ny+ry*.79),(0,ny+ry*.90),
                     (-rx*.60,ny+ry*.79),(-rx*1.18,ny+3),(-J*.87,S*.43)],
            jaw=[(-J*.82,S*.16),(-rx*.68,ny-1),(rx*.68,ny-1),(J*.82,S*.16),
                 (J*.70,S*.57),(rx*.87,ny+ry*.91),(0,ny+ry*1.22),(-rx*.87,ny+ry*.91),(-J*.70,S*.57)],
            bridge=[(-W*.35,-S*.72),(0,-S*.87),(W*.35,-S*.72),(W*.31,-S*.26),
                    (rx*.88,ny-ry*.62),(0,ny-ry*.43),(-rx*.88,ny-ry*.62),(-W*.31,-S*.26)],
            cheek=[],mouth=[(-J*.70,S*.52),(-rx*.70,ny+ry*.53),(0,ny+ry*.74),(rx*.70,ny+ry*.53),(J*.70,S*.52)],
            stripe=[],tusks=((rx*.94,ny+3),(-rx*.94,ny+3)),
            warts=[(sign*x,y,r) for sign in (-1,1) for x,y,r in [(J*.79,1,4.3),(rx*.96,ny-8,3.4),(J*.74,S*.47,5.7)]],
            crest=[(-W*.33,-S*.98),(-W*.12,-S),(W*.12,-S),(W*.33,-S*.98)])

    def head_frame(self,p,view):
        b=self.b
        base=(b.shoulder-2,-b.withers*.43) if view=='side' else (b.shoulder*.43,-b.withers*.48) if view=='quarter' else (0,-b.withers*.48)
        return add(p.origin,rot(base,p.tilt)),p.tilt+p.nod if view=='side' else 0.

    def hook_shape(self,p):
        at,angle=self.head_frame(p,'side')
        socket=self.head_landmarks('side')['tusks'][1]
        jaw_pivot=(-8,7)
        jaw_angle=angle+p.gape
        jaw_local=(socket[0]-jaw_pivot[0],socket[1]-jaw_pivot[1])
        root=add(add(at,rot(jaw_pivot,angle)),rot(jaw_local,jaw_angle))
        length=self.b.tusk*self.b.lower_tusk_ratio
        return [add(root,rot((x*length,y*length),jaw_angle))
                for x,y in [(-.55,-.46),(.30,-.85),(.85,-1.12),(1.14,-.70),
                            (1.14,.08),(.69,.37),(-.45,.22)]]

    def hook_hitbox(self):
        frames=[{'poly':[]} for _ in range(HOOK_FRAMES)]
        for i in HOOK_CONTACT:
            frames[i]['poly']=self.hook_shape(self.pose('attack_side',i,HOOK_FRAMES))
        xs,ys=zip(*(point for frame in frames for point in frame['poly']))
        return {'frames':frames,'poly':[(min(xs),min(ys)),(max(xs),min(ys)),
                                       (max(xs),max(ys)),(min(xs),max(ys))]}

    def head(self,c,p,view):
        b=self.b;q=self.p;L=b.face;S=b.skull
        at,angle=self.head_frame(p,view)
        def H(v):return add(at,rot(v,angle))
        f=self.head_landmarks(view);near_ear,far_ear=f['ears'];nx,ny,rx,ry=f['nose']
        # The near ear and far ear share a head anchor but retain their
        # own rotation and local pinna contour.
        far_angle=angle+(-10 if view=='side' else 4)-p.ears
        near_angle=angle+(8 if view=='side' else -4)+p.ears
        self.ear(c,H(far_ear),far_angle,view,False)
        self.ear(c,H(near_ear),near_angle,view,True)
        jaw_pivot=(-8,7) if view=='side' else (0,6)
        jaw_at=H(jaw_pivot);ja=angle+p.gape
        def local_j(v):return(v[0]-jaw_pivot[0],v[1]-jaw_pivot[1])
        with c.part('jaw',at=jaw_at,degrees=ja,parent='head',key=('jaw_v2',view)):
            shape(c,[local_j(v) for v in f['jaw']],mix_color(q.shade,q.base,.28),q.ink,1.35)
        def J(v):return add(jaw_at,rot(local_j(v),ja))
        tusk_far,tusk_near=f['tusks']
        def lower_socket(v):
            if not b.upper_tusk:return v
            x,y=v
            return (x*.72,y+4) if view=='front' else (x+2,y+4)
        def upper_socket(v):return (v[0],v[1]-4)
        if view!='front':
            self.tusk(c,J(lower_socket(tusk_far)),ja,view,False)
            if b.upper_tusk:self.tusk(c,H(upper_socket(tusk_far)),angle,view,False,upper=True)
        with c.part('head',at=at,degrees=angle,parent='torso',key=('head_v2',view,p.blink,round(p.bristle,2))):
            # Join the back of the skull to the neck without an artificial
            # outlined plate. Keep the exposed outline from crown to jaw.
            if view=='front':
                shape(c,f['outline'],q.base,q.ink,1.7)
            else:
                shape(c,f['outline'],q.base)
                line(c,f['outline'][1:-1],q.ink,1.65)
            # The side of the skull and the bridge are different planes.
            # The front view shows both cheeks surrounding the tapered
            # bridge, with the snout plane at the very end of it.
            if view=='front':
                W=b.front_skull_width;Jw=b.jowl_width
                for sign in (-1,1):
                    shape(c,[(sign*x,y) for x,y in [(Jw*.87,-S*.02),(W*.73,-S*.31),(W*.41,-S*.18),
                          (rx*.80,ny-3),(rx*.89,ny+4),(Jw*.68,S*.45)]],mix_color(q.base,q.shade,.50))
                    line(c,[(sign*x,y) for x,y in [(W*.44,-S*.22),(rx*.86,ny-ry*.76),(rx*.95,ny-ry*.42)]],q.shade,1.15)
            else:
                shape(c,f['cheek'],mix_color(q.base,q.shade,.55))
            shape(c,f['bridge'],mix_color(q.base,q.light,.43))
            if view=='front':
                # A narrow highlight bends over the forehead and snout.
                # Do not make the whole bridge a rectangular stripe.
                shape(c,[(-b.front_skull_width*.22,-S*.66),(0,-S*.78),
                         (b.front_skull_width*.17,-S*.62),(rx*.40,ny-ry*.94),
                         (-rx*.38,ny-ry*.91),(-b.front_skull_width*.14,-S*.10)],
                      mix_color(q.base,q.light,.70))
            if b.stripe:
                if view=='front':
                    for sign in (-1,1):
                        shape(c,[(sign*x,y) for x,y in [(b.jowl_width*.86,1),(b.jowl_width*.54,4),
                              (rx*.80,ny-5),(rx*.86,ny+1),(b.jowl_width*.67,S*.48),(b.jowl_width*.87,S*.34)]],q.stripe)
                else:shape(c,f['stripe'],q.stripe)
            # The snout rim overlaps the tapered bridge and lower lip.
            line(c,f['mouth'],q.ink,1.35)
            if b.cheek_beard:
                signs=(-1,1) if view=='front' else (-1,)
                for sign in signs:
                    for k in range(4):
                        xx=sign*(b.jowl_width*.68+k*1.8) if view!='side' else -15+k*3.4
                        yy=S*.52+k*.7
                        c.poly([(xx-2,yy-3),(xx-2.7,yy+7),(xx+3,yy+1)],q.crest,None)
            if b.wart:
                for x,y,r in f['warts']:
                    R=r*b.wart
                    if b.cheek_beard and view=='front' and abs(x)>b.jowl_width*.70:
                        # Warthog cheek pads extend the skull silhouette.
                        x+=math.copysign(R*.18,x)
                    # A raised rounded wart merges into the cheek rather
                    # than appearing as an outlined button.
                    shape(c,[(x-R,y),(x-R*.55,y-R*.56),(x+R*.34,y-R*.60),
                             (x+R,y-R*.04),(x+R*.34,y+R*.53),(x-R*.60,y+R*.45)],mix_color(q.base,q.shade,.25),mix_color(q.base,q.shade,.70),.9)
                    c.oval((x-R*.20,y-R*.20),R*.58,R*.29,mix_color(q.base,q.light,.40),None)
            for x,y,far in f['eyes']:
                # Slender lids sit under a heavier boar brow. The far
                # eye is smaller in quarter view and turns with the face.
                ex=(3.1 if far else 4.5);ey=(2.2 if far else 3.0)
                if p.blink:line(c,[(x-ex,y),(x,y+1),(x+ex,y)],q.ink,1.25)
                else:
                    c.oval((x,y),ex,ey,'#b98849',q.ink,1.05,angle=(-9 if view=='quarter' and far else 0))
                    offset=(.55 if far else .9) if view!='front' else 0.
                    c.oval((x+offset,y+.15),ex*.60,ey*.83,q.ink,None)
                    c.disk((x+offset-.65,y-.85),.78,'#f6e6c9',None)
                    line(c,[(x-ex-.5,y-.4),(x-ex*.1,y-ey),(x+ex+.45,y-.8)],q.ink,1.05)
                line(c,[(x-ex-1,y-3.3),(x,y-4.7-b.brow*.65),(x+ex+1,y-2.5)],q.shade,1.5+b.brow*.4)
            # The nasal disc is a flattened pad with an asymmetric
            # highlight and two nostrils in the projected views.
            if view=='side':
                c.oval((nx-.9,ny),rx,ry,q.snout,q.ink,1.4,angle=-7)
                c.oval((nx-.75,ny-ry*.34),rx*.59,ry*.38,mix_color(q.snout,q.light,.47),None,angle=-7)
                c.oval((nx+.9,ny-.7),1.9,2.9,q.ink,None,angle=-12)
            else:
                shape(c,[(nx-rx,ny-ry*.18),(nx-rx*.74,ny-ry*.73),(nx,ny-ry),
                         (nx+rx*.74,ny-ry*.73),(nx+rx,ny-ry*.18),(nx+rx*.85,ny+ry*.58),
                         (nx,ny+ry*.85),(nx-rx*.85,ny+ry*.58)],q.snout,q.ink,1.55)
                line(c,[(nx-rx*.65,ny-ry*.45),(nx,ny-ry*.66),(nx+rx*.56,ny-ry*.47)],mix_color(q.snout,q.light,.62),1.6)
                for sign in (-1,1):
                    sc=.84 if view=='quarter' and sign==1 else 1.
                    c.oval((nx+sign*rx*.43,ny-.1),rx*.22*sc,ry*.32*sc,q.ink,None,angle=sign*17)
            self.bristles(c,catmull_rom_path(f['crest'],closed=False,steps=3),p)
            # Short fur marks near the jaw, clear of the eye and warts.
            if not b.cheek_beard and view!='front':
                for k in range(4):
                    xx=-16+k*3.6;yy=S*.45+math.sin(k*1.8)*2
                    c.line([(xx-2,yy-1),(xx+1.3,yy+1.5)],q.shade,.85)
        # Both frontal tusks have the same visible length; neither cheek
        # is occluded. The quarter far tusk stays behind the head.
        if view=='front':
            self.tusk(c,J(lower_socket(tusk_far)),ja,view,False)
            if b.upper_tusk:self.tusk(c,H(upper_socket(tusk_far)),angle,view,False,upper=True)
        self.tusk(c,J(lower_socket(tusk_near)),ja,view,True)
        if b.upper_tusk:self.tusk(c,H(upper_socket(tusk_near)),angle,view,True,upper=True)

    def draw_scene(self,anim,i,n):
        view='side';p=self.pose(anim,i,n)
        if anim=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
        c=PartScene(self,subpixel=True);specs=self.leg_layout(view)
        self.tail(c,p,view)
        def foreground(spec):
            return spec[0].endswith('fore') if view=='front' else spec[0].startswith('near')
        for spec in specs:
            if not foreground(spec):self.leg(c,p,spec,view)
        self.torso(c,p,view)
        for spec in specs:
            if foreground(spec):self.leg(c,p,spec,view)
        self.head(c,p,view)
        if anim=='notice':
            with c.part('notice_mark',at=(self.CENTER+35,24),key='notice'):
                c.poly([(-2,-8),(2,-8),(1,2),(-1,2)],'#bf4134',self.p.ink,.8);c.disk((0,6),2,'#bf4134',None)
        if p.impact and self.b.tusk_hook:
            _,_,a,b,_,_,_=self.hook_shape(p)
            with c.part('hook_cue',at=a,key=('hook',i)):
                line(c,[(5,-5),(b[0]-a[0]+6,b[1]-a[1]-2),(10,7)],
                     '#f4e4c5',1.45)
        elif p.impact:
            with c.part('charge_cue',at=(p.origin[0]+self.b.shoulder+self.b.face+10,p.origin[1]-self.b.withers*.3),key='charge_cue'):
                for j in (-1,0,1):c.line([(0,j*7),(10,j*11)],'#f4e4c5',1.6)
        return c

    def render_frame(self,anim,i,n):
        im=self.draw_scene(anim,i,n).finish(ground_lock=anim=='death')
        return reflect(self,im) if anim=='turnaround' and i<2 else im

    def render(self,out_dir,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
        attack_hitboxes={'attack_side':self.hook_hitbox()} if self.b.tusk_hook else None
        sheet=build_sheet(target=self.TARGET_NAME,rows=self.ROWS,render_fn=self.render_frame,out_dir=out_dir,
            frame_size=self.FRAME_SIZE,auto_crop=False,actor_metadata=self.ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
            animation_key_map={name:name for name,_,_ in self.ROWS},pose_bodies='authored',
            attack_hitboxes=attack_hitboxes,sits_on_ground=True,parts=True,
            frame_transform_out=transform,tween_rows=self.TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,self.ROWS,self.render_frame,sheet,transform,out_dir,
                                   tween_rows=self.TWEENS,require_parts=True)
        return [sheet[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if sheet.get(k)]+list(parts.values())
