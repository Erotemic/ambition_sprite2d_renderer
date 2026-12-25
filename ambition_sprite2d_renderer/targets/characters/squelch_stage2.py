"""Squelch Stage II: darker mid-metamorphosis grotesque with a low scalloped neck ruff.

The spotted head organs are absent after metamorphosis. Stage II darkens
back toward Squelch's earthy palette, the eyes enlarge and spread apart,
and the body begins to elongate into a more uncanny crouched form.
The original Squelch target is untouched.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ._grotesque_great_scene import great_density
from ...authoring import rigdoc
from ...authoring.facing_rows import FacingRows
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.part_scene import PartScene as BaseScene
from PIL import Image
from ...authoring.rig import (add, sub, rotate_point, lerp_tuple, frame_phase,
                              smooth_track, smoothstep, yaw_camera)
from ...authoring.skeleton import two_bone_ik_spatial
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import Gait
from ...core.measure import body_metrics_for_box
from ._primate_family import curve, line, paint_primate_segment, tint
from ._grotesque_arrival import arrival_source

TARGET_NAME = 'squelch_stage2'
SCALE = 4 / 3
LOGICAL_SIZE = (318, 270)
LOGICAL_CX, LOGICAL_GROUND = 159., 252.
FRAME_SIZE = tuple(v * 4 // 3 for v in LOGICAL_SIZE)
CX, GROUND = LOGICAL_CX * SCALE, LOGICAL_GROUND * SCALE
# Only the creature's load-bearing body, not its lace and ribbons.
BODY_BOX = tuple(round(v*SCALE) for v in (115, 117, 203, 253))
SIDE_YAW = 58.

class PartScene(BaseScene):
    """Four authoring samples per unit, three samples per published pixel."""
    s = 4
    local_size = (384, 320)
    center = (192, 146)

    def _render(self, ground_lock, *, raster_input):
        size = tuple(side * 3 for side in self.module.FRAME_SIZE)
        frame = (rigdoc.raster_input_canvas(size) if raster_input
                 else Image.new('RGBA', size))
        if not self.ops:
            rigdoc.composite_canvas(frame, Image.new('RGBA', (1, 1)))
        dy = 0
        if ground_lock and (bounds := self.visible_y_bounds()) is not None:
            dy = self._ground_delta(LOGICAL_GROUND + .75, bounds[1])
        for draw in self.ops:
            binding = {'part_parent': draw.parent} if draw.bound else {}
            rigdoc.blit_rotated(frame, draw.image, draw.pivot,
                (draw.at[0], draw.at[1] + dy), draw.degrees,
                part_name=draw.name, scale_y=draw.scale_y,
                resample_local=draw.resample_local, **binding)
        return rigdoc.downsampled_canvas(frame, self.module.FRAME_SIZE,
                                         Image.Resampling.LANCZOS)

TURN_YAWS = (-70., -52.5, -35., -17.5, 0., 17.5, 35., 52.5, 70.)
WINDUP_MS, ACTIVE_MS, RECOVERY_MS = 350, 125, 450
MOVE_MS = WINDUP_MS + ACTIVE_MS + RECOVERY_MS
BASE_ROWS = [('idle',16,90),('walk',16,85),('talk',20,75),
             ('front_idle',16,90),('front_talk',20,75),('profile_idle',16,90),
             ('back_idle',16,90),('turnaround',9,65),('unfurl',24,70),
             ('notice',10,60),('windup',14,25),('attack_side',37,25),
             ('hit',8,55),('transform',20,70),
             ('death',18,65),('death_idle',4,160)]
FACING = FacingRows.from_animations({r:{'frames':n,'duration_ms':ms} for r,n,ms in BASE_ROWS},None,alternate=True)
ROWS = FACING.rows()
MIRROR_OF = FACING.mirror_of
TWEENS = []
LOOPS = {'idle','walk','talk','front_idle','front_talk','profile_idle','back_idle','death_idle'}

INK = '#2a1d16'
FUR = '#60402b'; FUR_DARK = '#39251b'; FUR_LIGHT = '#896045'
SKIN = '#916447'; SKIN_DARK = '#5e3d29'; SKIN_LIGHT = '#bb906c'
FACE = '#a77953'; FACE_DARK = '#694529'; FACE_LIGHT = '#c59971'
EAR = '#e2cfaa'; EAR_SHADE = '#a58b69'; EAR_LIGHT = '#fff0cf'
LACE_DARK = '#957b5d'; STITCH = '#d0ac7c'
SPOT = '#5f4331'; MOUTH = '#2b1c16'; LIP = '#b88b6f'
EYE = '#1b120d'
TOOTH = '#e7d4b2'; TOOTH_LIGHT = '#fff0d5'; TOOTH_SHADE = '#bfa588'
ARM_LENGTHS = (43.,43.)
LEG_LENGTHS = (30.,28.)
GAIT = Gait(stride=25.,stance=.69,lift=8.,swing='cosine')

ACTOR_METADATA = {
    'actor':{'character_id':TARGET_NAME,'display_name':'Squelch II'},
    'body':{'body_plan':'Biped','body_kind':'Standard','mass_class':'Medium',
            'traits':['magical','grotesque','squelch_family','lace_membranes'],'locomotion_hint':'Walk'},
    'capabilities':{'traversal':{'walk':True,'door_access':['public']},
                    'interactions':{'talk':True,'open_doors':['public']}},
    'brain':{'default_preset':'patrol_peaceful'},'actions':{'default_preset':'peaceful'},
    'visual':{'default_pose':'idle','portrait':{'animation':'front_idle','frame':0,
        'face_guide':{'center':{'x':CX,'y':(LOGICAL_GROUND-101)*SCALE},
                      'size':{'w':144.,'h':150.},'source_size':{'w':FRAME_SIZE[0],'h':FRAME_SIZE[1]}}}},
    'tags':['magical','grotesque','squelch_family'],
    'authoring_description':'Middle-stage Squelch after the spotted head lobes molt away: darker brown body, larger wide-set eyes, a forward-weighted crouch with elongated arms, and a low ivory scalloped neck ruff. Role and transformation mechanics remain separate.',
    'animation_bindings':{key:{'animation':row,'events':[]} for key,row in {
        'default':'idle','locomotion.walk':'walk','locomotion.turnaround':'turnaround',
        'interaction.talk':'talk','combat.hurt':'hit','combat.death':'death'}.items()},
}
# The swipe is available for later combat authoring, not enabled by default.

@dataclass(frozen=True)
class Pose:
    cycle: float = 0.
    stride: float = 0.
    alert: float = 0.
    load: float = 0.
    strike: float = 0.
    hurt: float = 0.
    dead: float = 0.
    opacity: float = 1.
    blink: float = 0.
    follow: float = 0.
    speech: float = 0.
    unfurl: float = 0.


def attack_pose(ms):
    if ms < WINDUP_MS:
        t=ms/WINDUP_MS
        strike=smoothstep(max(0.,(t-.73)/.27))
        return Pose(load=smooth_track(t,[(0,0),(.46,1),(.73,1),(1,0)]),strike=strike,
                    follow=-math.sin(math.pi*t)*.35)
    if ms < WINDUP_MS+ACTIVE_MS:
        return Pose(strike=1.)
    t=min(1.,(ms-WINDUP_MS-ACTIVE_MS)/RECOVERY_MS)
    return Pose(strike=1.-smoothstep(t),
                follow=math.sin(math.tau*t)*math.sin(math.pi*t))


def pose(row,i,n):
    if row=='transform':row,i,n=arrival_source(i,n,'unfurl',24,8)
    t=frame_phase(i,n,row in LOOPS)
    if row in ('idle','front_idle','profile_idle','back_idle'):
        return Pose(cycle=t,blink={9:.5,10:1.,11:.5}.get(i,0.))
    if row in ('talk','front_talk'):
        syllables=[(0,.05),(.08,.65),(.17,.14),(.27,.96),(.38,.24),(.49,.06),
                   (.60,.82),(.71,.22),(.81,.72),(.91,.13),(1,.05)]
        return Pose(cycle=t,speech=smooth_track(t,syllables),
                    follow=.08*math.sin(math.tau*t),blink={13:.5,14:1.,15:.5}.get(i,0.))
    if row=='unfurl':
        k=smooth_track(t,[(0,0),(.18,.35),(.42,1),(.65,1),(.85,.45),(1,0)])
        return Pose(cycle=t,alert=.6*k,unfurl=k,speech=.3*k,follow=.15*math.sin(math.tau*t))
    if row=='walk':return Pose(cycle=t,stride=1.)
    if row=='turnaround':return Pose()
    if row=='notice':return Pose(alert=smooth_track(t,[(0,0),(.38,1),(1,.68)]),
                                 follow=math.sin(math.tau*t)*math.sin(math.pi*t)*.55)
    if row=='windup':return attack_pose(i*25)
    if row=='attack_side':return attack_pose(i*25)
    if row=='hit':return Pose(hurt=math.sin(math.pi*t))
    if row=='death':return Pose(dead=smoothstep(min(1.,t/.8)),opacity=1.-max(0.,t-.77)/.23)
    if row=='death_idle':return Pose(dead=1.,opacity=0.)
    raise ValueError(row)


def anchors(p):
    wave=math.sin(math.tau*p.cycle)
    bob=1.10*wave*(1-p.stride)-2.55*abs(wave)*p.stride
    y=LOGICAL_GROUND-43+bob+6*p.load-4*p.alert+3*p.hurt+19*p.dead
    z=10*p.strike-7*p.load-7*p.hurt-8*p.dead
    hip=(0.,y,z)
    shoulder=(0.,y-44+8*p.load-7*p.alert+24*p.dead,z+28+11*p.strike+12*p.dead)
    head=(0.,shoulder[1]-14+5*p.load+8*p.dead,shoulder[2]+16+4*p.strike+7*p.dead)
    return hip,shoulder,head


def limb_geometry(p,side,fore):
    hip,sh,_=anchors(p)
    root=(side*(24 if fore else 21), (sh if fore else hip)[1]+(3. if fore else 0.),
          (sh if fore else hip)[2]-(2. if fore else 0.))
    step,lift=GAIT.foot_offset(p.cycle,0. if side>0 else .5)
    if fore:
        # Long, low-slung arms mark the developing new body plan.
        # Hands nearly touch the ground at rest, but remain free to gesture.
        rest=(side*33.,LOGICAL_GROUND-23.+(1. if side>0 else -1.),sh[2]+21.)
        walk=(side*32.,LOGICAL_GROUND-26.-.95*lift,sh[2]-step*.85+12.)
        goal=lerp_tuple(rest,walk,p.stride)
        # Raise both hands defensively; one leads the swipe.
        goal=lerp_tuple(goal,(side*(26.+10*p.unfurl),sh[1]+15.-5*p.unfurl,sh[2]+27.),p.alert)
        goal=lerp_tuple(goal,(side*27.,sh[1]+22.,sh[2]-8.),p.load)
        goal=lerp_tuple(goal,(side*(13 if side>0 else 23),sh[1]+(10 if side>0 else 23),sh[2]+(57 if side>0 else 41)),p.strike)
        goal=lerp_tuple(goal,(side*28.,sh[1]+9.,sh[2]+12.),p.hurt)
        goal=lerp_tuple(goal,(side*25.,LOGICAL_GROUND-5,sh[2]+32),p.dead)
        pole=(side*.90, .38, -.65)
        lengths=ARM_LENGTHS
    else:
        goal=(side*23.,LOGICAL_GROUND-5-lift*p.stride,4.+step*p.stride)
        goal=lerp_tuple(goal,(side*21.,LOGICAL_GROUND-5,12 if side>0 else -13),p.strike)
        goal=lerp_tuple(goal,(side*29.,LOGICAL_GROUND-5,hip[2]-14),p.dead)
        pole=(side*.62,-.06,1.)
        lengths=LEG_LENGTHS
    mid,tip=two_bone_ik_spatial(root,goal,*lengths,pole,fold_margin=.3,extension_margin=.3)
    return root,mid,tip,goal


def camera(yaw):return yaw_camera(yaw,LOGICAL_CX,depth_to_y=.075)


def draw_limb(c,p,side,fore,yaw,P,far):
    name=('left' if side<0 else 'right')+('_arm' if fore else '_leg')
    a,b,d,_=limb_geometry(p,side,fore)
    pa,pb,pd=map(P,(a,b,d))
    radii=(16.4,10.8,7.3) if fore else (19.2,11.5,6.5)
    if fore:
        color,light,shade=(SKIN,SKIN_LIGHT,SKIN_DARK) if not far else (SKIN_DARK,SKIN,FACE_DARK)
    else:
        color,light,shade=(FUR,FUR_LIGHT,FUR_DARK) if not far else (FUR_DARK,FUR,INK)
    paint_primate_segment(c,name+'_upper',pa,pb,*radii[:2],color,light,shade,parent='torso',upper=True,fore=fore)
    paint_primate_segment(c,name+'_lower',pb,pd,*radii[1:],color,light,shade,parent=name+'_upper',upper=False,fore=fore)
    co=math.sin(math.radians(yaw))
    if fore:
        # Point the palm towards the reach (or loosely follow the forearm).
        # The same anatomical digits are retained in both facings.
        angle=math.degrees(math.atan2(pd[1]-pb[1],pd[0]-pb[0]))
        grab=round(max(0.,.24+.50*p.load-.24*p.strike-.20*p.alert+.35*p.dead)*5)/5
        scale=(2.60,2.32)
    else:
        angle=0.
        toe_dir=co+side*.32*math.cos(math.radians(yaw))
        grab=0.;scale=(2.45*(.52+.48*min(1.,abs(toe_dir))),2.05)
    # For the foot keep the toes down when facing left; for a hand the
    # local rotation is allowed to follow the wrist in the scene.
    flip_x=not fore and toe_dir<0
    if fore:
        # During idle and walking, gravity curls the fingers toward the
        # ground. The swipe straightens the wrist, not the cloth cuff.
        relaxed=90.-24.*co
        weight=(.66-.24*p.stride)*(1.-.88*p.strike)*(1.-.50*p.unfurl)
        angle+=weight*((relaxed-angle+180.)%360.-180.)
    with c.part(name+'_digits',at=pd,degrees=angle,parent=name+'_lower',key=('digits',fore,far,grab,scale,side,flip_x)):
        if not c.cached:
            if fore:draw_clawed_hand(c,grab,far,side)
            else:
                # Keep the planted toes oriented anatomically.
                draw_clawed_foot(c,scale[0]/2.45,flip_x,far)


def draw_clawed_hand(c,grab,far,side):
    """Broad, relaxed grasping hand with separate curved fingers."""
    col=SKIN_DARK if far else SKIN
    hi=tint(col,SKIN_LIGHT,.52)
    shade=tint(col,INK,.42)
    nail=tint(TOOTH_SHADE,SKIN_DARK,.24)
    # Palm merges with the wrist and opens into the finger roots.
    curve(c,[(-4,-5.5),(0,-6.7),(5,-7.2),(9,-5.7),(10,-1.4),
             (9,5.6),(5,7.5),(-1,6.5),(-4,4)],col,INK,1.05)
    for j in range(4):
        y=-5.1+3.4*j
        length=(18.3-2.0*abs(j-1.5))*(1-.25*grab)
        knuckle=(10.,y*1.12)
        end=(length,y*1.60+1.6+3.5*grab)
        tip=(end[0]+2.3-2.0*grab,end[1]+2.3+1.3*grab)
        curve(c,[(5,y-1.85),(knuckle[0],knuckle[1]-1.9),
                 (end[0],end[1]-1.3),(tip[0],tip[1]-.7),
                 (end[0]+.1,end[1]+1.5),(knuckle[0]-.8,knuckle[1]+1.7),
                 (5,y+1.75)],col,INK,.75)
        curve(c,[(end[0]-1.5,end[1]-1.2),(end[0]+.3,end[1]-1.4),tip,
                 (tip[0]-.8,tip[1]+.35),(end[0]-1.1,end[1]+.8)],nail,shade,.55)
        line(c,[(7,y-.4),(knuckle[0],knuckle[1]-.65),(end[0]-2,end[1]-.35)],hi,.65)
    # A continuous palm highlight, not a separate knuckle ring.
    curve(c,[(-2,-4.4),(2,-5.0),(5,-4.4),(7,-2.4),(5,.1),(0,2.1),(-2,.6)],hi)
    curve(c,[(-1,-3.4),(0,-7.3),(3,-10.0),(6.5,-10.2),(9,-8.1),(9.5,-6.1),
             (7.8,-5.4),(5.5,-7.2),(3,-5.9),(1,-2.2)],col,INK,.8)
    curve(c,[(7.3,-9),(9,-8.2),(10.1,-6.1),(8.6,-5.7),(7.6,-6.8)],nail,shade,.6)


def draw_clawed_foot(c,foreshorten,flip,far):
    s=-1 if flip else 1
    # Use the same stable ground contact as the existing spatial leg.
    col=SKIN_DARK if far else SKIN
    hi=SKIN if far else SKIN_LIGHT
    def Q(x,y):return (s*x*foreshorten,y)
    def S(points,fill,edge=None,w=.9):curve(c,[Q(*p) for p in points],fill,edge,w)
    S([(-7,-2),(-5,-5),(1,-6),(8,-4),(14,-1),(16,3),(9,5),(-3,4),(-7,1)],col,INK,1.15)
    S([(-4,-3),(0,-4),(6,-3),(8,-.8),(4,1),(-2,.3)],hi)
    for j in range(3):
        x=7+j*3.2;y=.9+(j-1)*.5
        S([(x-1.7,y-1.6),(x+1.1,y-2),(x+3.4,y+1.1),(x+2.8,y+3.4),
           (x-.8,y+2.4),(x-1.7,y+.1)],TOOTH,TOOTH_SHADE,.75)


def draw_torso(c,p,yaw,P):
    hip,sh,_=anchors(p)
    a,b=P(hip),P(sh)
    length=math.dist(a,b)
    angle=math.degrees(math.atan2(b[0]-a[0],a[1]-b[1]))
    # Local vertical spine: Stage II begins to stretch upward and forward.
    # The haunches remain broad, but the shoulder cage lengthens and narrows.
    width=math.hypot(33*math.cos(math.radians(yaw)),26*math.sin(math.radians(yaw)))
    L=41.
    with c.part('torso',at=a,degrees=angle,scale_y=max(.35,length/L),key=('torso',yaw)):
        if not c.cached:
            w=width
            curve(c,[(-w*.96,2),(-w-3,-10),(-w-2,-26),(-w*.78,-39),(-w*.32,-48),(w*.26,-49),
                     (w*.71,-40),(w*.97,-24),(w*.90,-8),(w*.66,7),(w*.10,15),(-w*.46,13)],FUR,INK,1.65)
            curve(c,[(-w*.77,-18),(-w*.56,-34),(-w*.18,-42),(w*.20,-41),(w*.49,-33),(w*.20,-25),
                     (-w*.10,-24),(-w*.39,-17),(-w*.58,-7)],FUR_LIGHT)
            curve(c,[(w*.79,-25),(w*.74,-12),(w*.71,2),(w*.25,10),(-w*.30,8),(-w*.09,2),
                     (w*.26,-3),(w*.46,-14)],FUR_DARK)
            # Long chest fur follows the curved chest rather than a set
            # of disconnected dark patches.
            curve(c,[(-w*.62,-25),(-w*.34,-32),(w*.02,-34),(w*.40,-27),
                     (w*.46,-12),(w*.27,-7),(w*.12,-2),(0,-8),(-w*.13,-4),
                     (-w*.28,-11),(-w*.43,-8),(-w*.60,-15)],tint(FUR,FUR_LIGHT,.52))
            for x,y,dx in [(-15,-23,1.),(-9,-16,1.5),(5,-21,-1.),(13,-12,-1.3),(-6,-5,1.)]:
                curve(c,[(x-1.5,y-3),(x+dx,y),(x-.5,y+4),(x-1.0,y)],
                      tint(FUR,FUR_DARK,.44))
            # New pigmentation after the molt follows the curved torso.
            # Keep it sparse, like the speckles on the former head lobes.
            for x,y,rx,ry in [(-.67,-29,1.5,1.1),(-.53,-33,1.1,.9),(-.77,-21,1.2,.9),
                              (.62,-30,1.4,1.),(.75,-22,1.1,.8),(.48,-32,1.,.8)]:
                c.oval((w*x,y),rx,ry,tint(FUR,FUR_DARK,.64),None)
            # The chin and upper shoulder meet in a soft, warm ruff.
            curve(c,[(-w*.57,-36),(-w*.18,-41),(w*.22,-41),(w*.63,-36),
                     (w*.44,-29),(w*.12,-31),(-w*.07,-27),(-w*.28,-30),(-w*.42,-29)],
                  tint(FUR,FUR_LIGHT,.32))


def _hole(c, at, rx, ry, angle=0.):
    """A real cutout of the part raster, including a raised stitch border."""
    c.oval(at,rx+1.0,ry+1.0,EAR_LIGHT,LACE_DARK,.38,angle)
    c.oval(at,rx,ry,(0,0,0,0),LACE_DARK,.42,angle)


def lace_membrane(c,name,at,angle,length,width,curl,roll,*,parent,shade=False):
    """A small perforated scallop of the remnant lower-neck organ."""
    L=32.
    width=max(5.,round(width*2)/2)
    curl=round(curl*2)/2; roll=round(roll*4)/4
    with c.part(name,at=at,degrees=angle,scale_y=max(.09,length/L),parent=parent,
                key=('ruff',width,curl,roll,shade)):
        if c.cached:return
        w=width
        def W(v):return w*(.65+.35*math.sin(math.pi*min(1.,v)*.82)**.65)*(1-.18*v*v)
        def P(u,v):return (u*W(v)+curl*v*v,L*v+roll*u*4*v*v)
        left=[];right=[]
        for i in range(33):
            v=i/32
            scallop=1.+.045*math.sin(math.tau*3*v-.5)*(math.sin(math.pi*v)**.5)
            left.append(P(-scallop,v));right.append(P(scallop,v))
        tip=[]
        for i in range(25):
            a=math.pi*i/24; u=-math.cos(a)
            v=1.+.075*math.sin(a)*(1+.40*math.cos(6*a))
            tip.append((u*W(1.)+curl*v*v,L*v+roll*u*4*v*v))
        fill=tint(EAR,EAR_SHADE,.48) if shade else EAR
        c.poly([(-w*.55,-3)]+left+tip[1:-1]+right[::-1]+[(w*.55,-3)],fill,LACE_DARK,.68)
        curve(c,[P(*q) for q in [(-.91,.14),(-.94,.38),(-.93,.72),(-.65,.94),(-.17,1.),(-.30,.68),(-.28,.43),(-.30,.20)]],
              tint(EAR,EAR_SHADE,.80 if shade else .55))
        curve(c,[P(*q) for q in [(0,.08),(.52,.20),(.83,.42),(.83,.73),(.51,.92),(.23,.87),(.23,.56),(.15,.30)]],
              tint(EAR,EAR_LIGHT,.40 if shade else .78))
        # The collar is a remnant of the former organ, not a rosette
        # necklace: a few small openings near the scalloped free edge.
        for side in (-1,1):
            line(c,[P(side*.82,i/24) for i in range(3,24)],EAR_LIGHT if not shade else STITCH,.7)
            _hole(c,P(side*.54,.78),.8,1.5,side*12)
        _hole(c,P(0,.87),1.,1.5,0.)
        line(c,[P(0,.14),P(-.06,.36),P(0,.57)],STITCH,.7)
        line(c,[P(-.54,.97),P(0,1.038),P(.54,.97)],EAR_LIGHT,.9)


def draw_ruff(c,p,yaw,P,depth,near_pass):
    """A low collar, spatially attached to the shoulder/neck junction.

    Far scallops sit behind the head; near scallops sit on the chest.
    Nothing is anchored to the crown or extends above the brow.
    """
    _,sh,_=anchors(p)
    records=[]
    for j in range(7):
        a=math.tau*j/7
        # The head sits forward of the shoulder. Follow that junction
        # instead of placing the ruff around the head center.
        r=(math.sin(a)*15.5,sh[1]+1.5,sh[2]+8+math.cos(a)*13.5)
        outward=9+7*p.unfurl
        drift=1.6*p.stride*math.sin(math.tau*p.cycle+j*.7)
        end=(r[0]+math.sin(a)*outward,r[1]+17.5-4.5*p.unfurl+drift,
             r[2]+math.cos(a)*outward*.65)
        pa,pb=P(r),P(end);delta=sub(pb,pa)
        d=depth(r)
        if (d>=depth((0,sh[1]+1.5,sh[2]+8)))!=near_pass:continue
        records.append((d,j,pa,delta))
    for d,j,pa,delta in sorted(records):
        angle=math.degrees(math.atan2(-delta[0],delta[1]))
        lace_membrane(c,f'ruff_{j}',pa,angle,math.hypot(*delta),11.5,
                      1.4*math.sin(j*2),.35*math.cos(j),parent='torso',shade=not near_pass)


def head_transform(p,yaw):
    P,_=camera(yaw)
    _,_,h=anchors(p)
    pitch=math.sin(math.radians(yaw))*(7*p.load-11*p.alert+13*p.strike-18*p.hurt+48*p.dead)
    pitch+=(-2*math.cos(math.radians(yaw))+3*math.sin(math.radians(yaw)))*(1-p.dead)
    pitch+=2*math.sin(math.tau*p.cycle)*(1-p.stride)
    return P(h),pitch


def mouth_teeth(mx, my, mw, mh, sign):
    """The four uneven fangs visible in the painting, in muzzle coordinates.

    The upper left is a long inward-pointing fang; its partner is shorter.
    The lower left is nearer the center of the jaw, while the lower right
    projects from the high side of the lower rim. Keep the upper roots on
    the stationary upper lip and the lower roots attached to the moving jaw.
    The local head art reflects at a negative yaw; compensate so the
    asymmetric dental pattern does not exchange sides during a turn.
    """
    top, bottom = my-mh, my+mh
    def fang(x, y, width, length, lean, upper):
        d = 1. if upper else -1.
        return tuple((mx + sign * (x + dx), y + dy * d) for dx, dy in (
            (-width*.52, -.55), (width*.52, -.40),
            (width*.32+lean*.35, length*.54), (lean, length),
            (lean*.48-width*.27, length*.57)))
    return (
        fang(-.63*mw, top+2.9, 2.9, 4.9, 1.5, True),
        fang(.43*mw, top+1.8, 2.4, 3.5, -.25, True),
        fang(-.22*mw, bottom-.85, 2.8, 5.1, -1.1, False),
        fang(.69*mw, bottom-.25*mh, 2.5, 3.8, -1.7, False),
    )


def draw_head(c,p,yaw):
    pos,pitch=head_transform(p,yaw)
    yawr=math.radians(yaw); co=math.cos(yawr); si=math.sin(yawr)
    sign=1 if si>=0 else -1
    profile=abs(si); frontal=abs(co)
    # Quantize deforming expression shapes; head motion is continuous.
    gape=round(min(1.,max(0.,.44+.33*p.alert+.28*p.strike-.23*p.load+.08*p.hurt-.40*p.dead+.50*p.speech))*8)/8
    blink=round(max(p.blink,smoothstep(p.hurt),smoothstep(min(1.,p.dead/.7)))*4)/4
    with c.part('head',at=pos,degrees=pitch,parent='torso',key=('head',yaw,gape,blink)):
        if not c.cached:
            def Q(x,y):return (sign*x,y)
            def shape(points,fill,edge=None,w=1.2):curve(c,[Q(*v) for v in points],fill,edge,w)
            def stroke(points,fill,w=1.):line(c,[Q(*v) for v in points],fill,w)
            def oval(x,y,rx,ry,fill,edge=None,w=1.,angle=0.):c.oval(Q(x,y),rx,ry,fill,edge,w,angle*sign)
            if co < -.7:
                oval(0,-1,35,30,FUR_DARK,INK,1.4)
                oval(-3,-4,31,27,FUR,None)
                shape([(-22,-11),(-20,-24),(-7,-30),(10,-29),(22,-19),(16,-13),
                       (4,-20),(-9,-18)],FUR_LIGHT)
                # The molt leaves organic pigment speckles, not a cap.
                for x,y,r in [(-13,-20,1.5),(-4,-25,1.7),(7,-22,1.1),(14,-17,1.4),(-9,-13,1.)]:
                    oval(x,y,r,r*.82,SPOT,None)
                return
            # Bare, rounded bulbous head with a raised brow and soft cheek
            # planes. The original face and four fangs stay recognizable.
            w=math.hypot(35.0*frontal,30.2*profile)
            dx=15*profile
            shape([(-w,-5),(-w*.93,-19),(-w*.60,-29),(-w*.12,-33),(w*.44,-29),
                   (w*.86,-20),(w,-6),(w*.97,8),(w*.67,20),(w*.1,26),
                   (-w*.46,24),(-w*.87,13)],FUR,INK,1.6)
            shape([(-w*.83,-6),(-w*.76,-19),(-w*.43,-28),(w*.06,-30),(w*.53,-24),
                   (w*.82,-12),(w*.79,7),(w*.48,19),(w*.05,23),(-w*.35,18),(-w*.68,9)],FACE)
            shape([(-w*.71,-12),(-w*.54,-23),(-w*.14,-27),(w*.20,-23),(w*.10,-15),
                   (-w*.25,-8),(-w*.51,-6)],FACE_LIGHT)
            # Sparse markings echo the former spotted lobes without adding
            # any separate forehead decoration or ears.
            for x,y,r in [(-.56,-22,1.7),(-.36,-26,1.2),(-.12,-27,1.6),(.12,-25,1.0),
                           (.33,-21,1.4),(.55,-17,1.0),(-.68,-16,1.1)]:
                oval(w*x,y,r,r*.76,SPOT,None)
            # The eyes spread toward the lateral skull, not just away
            # from each other on a flat face. Each projects with yaw;
            # the far eye narrows and is hidden behind the near cheek.
            near_x=5.5*profile-19.0*frontal
            far_x=10.5*profile+19.0*frontal
            near_r=12.5+1.1*profile
            eyes=[(near_x,-10.5+1.0*profile,near_r,12.4)]
            visible=smoothstep(max(0.,min(1.,(frontal-.22)/.62)))
            if visible>.03:
                eyes.append((far_x,-10.5-1.1*profile,12.5*(.28+.72*visible),12.4*visible**.30))
            for x,y,rx,ry in eyes:
                ratio=min(1.,rx/10.)
                oval(x,y,rx+1.5*ratio,ry+1.3,FACE_DARK)
                oval(x,y+.4,rx+.6*ratio,ry+.35,tint(FACE,FACE_LIGHT,.5))
                if blink>=.99:
                    stroke([(x-rx,y),(x,y+1.7),(x+rx,y-.4)],INK,1.5*ratio)
                else:
                    h=ry*(1-.86*blink)
                    oval(x,y+.8*blink,rx*.92,h,EYE,INK,.65)
                    oval(x+rx*.23,y+h*.32,rx*.43,h*.43,'#362318')
                    oval(x-rx*.27,y-h*.34,rx*.25,h*.28,'#fff4df')
                    oval(x+rx*.27,y+h*.34,rx*.09,h*.10,'#b9997e')
            # A rounded, open dark muzzle with a subtle pale lower rim.
            # The head is broad-eyed and the face feels more larval than Stage I.
            mx=dx+1.5; mh=7.3+8.0*gape; mw=8.4+1.4*gape
            # Keep the nose and upper lip stationary; only the jaw drops.
            my=.85+mh
            # Soft cheeks gather around an organic gape. It is not a
            # separate circular muzzle or a mechanical gas-mask filter.
            shape([(mx-mw-7,my-5),(mx-mw-2,my-mh+1),(mx-2,my-mh-3),(mx+mw*.7,my-mh+1),
                   (mx+mw+2,my-4),(mx+mw+3,my+4),(mx+mw*.6,my+mh+2),
                   (mx-mw*.4,my+mh+4),(mx-mw-3,my+7)],tint(FACE,FACE_LIGHT,.20))
            shape([(mx-mw*.74,my-mh+2),(mx-2,my-mh),(mx+mw*.7,my-mh+3),
                   (mx+mw,my-1),(mx+mw*.78,my+mh*.72),(mx+2,my+mh),
                   (mx-mw*.64,my+mh*.64),(mx-mw,my+1)],MOUTH,INK,.85)
            shape([(mx-mw*.70,my+4),(mx-2,my+mh-2),(mx+mw*.62,my+mh*.65),
                   (mx+mw*.52,my+mh*.88),(mx+1,my+mh+1.5),(mx-mw*.65,my+mh*.74)],LIP)
            if gape>.45:
                shape([(mx-4,my+mh-5),(mx-1,my+mh-6),(mx+3,my+mh-5),(mx+4,my+mh-3),
                       (mx+1,my+mh-2)],'#995e50')
            # Four separate ivory fangs, not a continuous white smile.
            # These remain part of the head raster so they move with the
            # same jaw shape through idle, notice, attack and collapse.
            for points in mouth_teeth(mx,my,mw,mh,sign):
                c.poly([Q(*v) for v in points],TOOTH,TOOTH_SHADE,.48)
                a, _, _, tip, _ = points
                c.line([Q(*a),Q(*tip)],TOOTH_LIGHT,.65)
            # A small highlight at the near cheek joins the upper muzzle
            # to the skin plane, softening the border of the dark gape.
            shape([(mx-mw-4,my-8),(mx-mw-2,my-9),(mx-mw*.8,my-6),
                   (mx-mw-2,my-3),(mx-mw-5,my-4)],tint(FACE,FACE_LIGHT,.28))
            # Short dark nose at the upper lip, with whiskers rooted in
            # the cheek pads. Retain the short rounded muzzle.
            oval(mx-1.4,my-mh-1.5,3.7,2.5,'#553728',INK,.8)
            oval(mx-2.4,my-mh-2.4,1.4,.65,'#bd9474')
            for side in (-1,1):
                if side<0 and profile>.9:continue
                x=mx+side*mw*.87
                for j in range(2):
                    yy=9.5+j*3.6
                    oval(x,yy,.7,.7,FACE_DARK)
                    stroke([(x,yy),(x+side*(8+2*j),yy-4+j*2),(x+side*(13+2*j),yy-4+j*4)],'#e1c6aa',.75)


def view_frame(p,yaw):
    P,depth=camera(yaw)
    c=PartScene(sys.modules[__name__],subpixel=True)
    hip,sh,_=anchors(p)
    sides=sorted((-1,1),key=lambda side:depth((side*18,sh[1],sh[2])))
    far,near=sides
    shade_far=abs(yaw)>20
    if math.cos(math.radians(yaw))<-.7:
        draw_limb(c,p,far,False,yaw,P,True)
        draw_limb(c,p,near,False,yaw,P,False)
        draw_limb(c,p,far,True,yaw,P,True)
        draw_limb(c,p,near,True,yaw,P,False)
        draw_torso(c,p,yaw,P)
        draw_ruff(c,p,yaw,P,depth,False)
        draw_ruff(c,p,yaw,P,depth,True)
        draw_head(c,p,yaw)
        return c.finish()
    # Both arms belong in front of the chest at a frontal yaw. In profile
    # the far elbow may lie behind the trunk instead.
    far_elbow=limb_geometry(p,far,True)[1]
    # Compare against the forward half of the shoulder volume rather than
    # its centerline: both shoulder caps are visible in a straight-on view.
    far_in_front=depth(far_elbow)>depth(sh)-18.*math.cos(math.radians(yaw))
    draw_limb(c,p,far,False,yaw,P,shade_far)
    if not far_in_front:draw_limb(c,p,far,True,yaw,P,shade_far)
    draw_torso(c,p,yaw,P)
    draw_ruff(c,p,yaw,P,depth,False)
    draw_limb(c,p,near,False,yaw,P,False)
    if far_in_front:draw_limb(c,p,far,True,yaw,P,shade_far)
    draw_limb(c,p,near,True,yaw,P,False)
    draw_ruff(c,p,yaw,P,depth,True)
    # The chin overlaps the shoulder; the arm no longer covers the face.
    draw_head(c,p,yaw)
    if p.dead:c.align_ground(LOGICAL_GROUND+1,weight=smoothstep(p.dead))
    im=c.finish()
    return rigdoc.faded_canvas(im,max(0.,p.opacity)) if p.opacity<.999 else im


def _render_frame(row,i,n):
    left=row in MIRROR_OF
    row=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if left else i] if row=='turnaround' else (
        180. if row.startswith('back_') else 0. if row.startswith('front_') else
        (88. if row.startswith('profile_') else SIDE_YAW)*(-1 if left else 1))
    return view_frame(pose(row,i,n),yaw)


TRACK_PARENTS={'head':'torso'}
TRACK_PARENTS.update({f'ruff_{j}':'torso' for j in range(7)})
for side in ('left','right'):
    for limb in ('arm','leg'):
        name=side+'_'+limb
        TRACK_PARENTS.update({name+'_upper':'torso',name+'_lower':name+'_upper',name+'_digits':name+'_lower'})


@great_density()
def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transforms={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),pose_bodies='authored',
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
        frame_transform_out=transforms,track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,out,transforms,out_dir,
        tween_rows=TWEENS,track_parents=TRACK_PARENTS,require_parts=True,
        gait_cycle_px={r:SCALE*GAIT.stride*math.sin(math.radians(SIDE_YAW))/GAIT.stance for r in ('walk','walk~mirrored')})
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
