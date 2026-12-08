"""Lacuna: a floating alien whose living mantle encloses an empty space.

The open, asymmetric mantle is anatomy, not a vehicle or a piece of clothing.
A small sensory body is suspended by three muscular bridges. Two prehensile
appendages and small respiratory vanes are articulated separately. These are
visual poses only: no locomotion, faction, or damage rule is imposed here.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
import sys

from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import (add, sub, mul, unit, perp, rotate_point,
                              frame_phase, smoothstep, yaw_camera)
from ...authoring.sheet_build import build_sheet
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'lacuna_alien'
FRAME_SIZE = (256, 256)
CX, GROUND = 128., 242.
BODY_BOX = (76, 48, 180, 243)
SIDE_YAW = 53.
BASE_ROWS = [('idle', 16, 85), ('walk', 20, 65), ('run', 16, 50),
             ('turnaround', 13, 45), ('talk', 16, 80), ('notice', 8, 70),
             ('windup', 10, 65), ('attack_side', 16, 50), ('hit', 8, 70),
             ('death', 16, 85), ('death_idle', 1, 200)]
MIRROR_OF = {r+'~mirrored':r for r,_,_ in BASE_ROWS if r!='turnaround'}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS if r!='turnaround']
LOOPS = {'idle','walk','run','talk'}
TWEENS = [r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS]
ACTOR_METADATA = {
    'actor':{'character_id':'npc_lacuna_alien','display_name':'Lacuna'},
    'body':{'body_plan':'Floating','body_kind':'Standard','mass_class':'Light',
            'locomotion_hint':'Hover','traits':['alien','floating','organic','asymmetric']},
    'visual':{'default_pose':'idle','portrait':{'animation':'talk','frame':0}},
    'tags':['alien','townsfolk'],
    'authoring_description':('A floating alien with an open asymmetric mineralized mantle, '
        'a suspended living sensory body and branching muscular manipulators. No conventional '
        'head, legs, cockpit or torso. The left and right anatomy is deliberately distinct.'),
    'animation_bindings':{k:{'animation':v,'events':[]} for k,v in (
        ('default','idle'),('locomotion.walk','walk'),('locomotion.run','run'),
        ('locomotion.turnaround','turnaround'),('dialogue.talk','talk'),
        ('combat.notice','notice'),('combat.windup','windup'),
        ('action.melee.primary','attack_side'),('combat.hurt','hit'),('combat.death','death'))},
}

INK='#18242c'
DEEP='#203e48'
DARK='#28525c'
TEAL='#3c7880'
SEA='#69a69e'
MINT='#b2d4b9'
PALE='#e3e7c8'
VEIN='#a96a68'
FLESH='#a95e70'
FLESH_DARK='#573746'
FLESH_LITE='#e3a08d'
CORAL='#f1c2a0'
BLACK='#1b2331'
IRIS='#7adac3'
GLINT='#e9fff2'


@dataclass(frozen=True)
class Pose:
    phase:float=0.
    bob:float=0.
    bank:float=0.
    drift:float=0.
    gesture:float=0.
    reach:float=0.
    alarm:float=0.
    collapse:float=0.
    sway:float=0.


def pose(row,t):
    a=math.tau*t
    if row=='idle':return Pose(t,bob=2.3*math.sin(a),bank=2*math.sin(a+.5),sway=4*math.sin(a))
    if row=='talk':return Pose(t,bob=1.8*math.sin(a),bank=-3+3*math.sin(a),gesture=.55+.45*math.sin(a*2),sway=5*math.sin(a+.4))
    if row in ('walk','run'):
        fast=row=='run'
        return Pose(t,bob=(3.4 if fast else 2)*math.sin(a),bank=(13 if fast else 7)+3*math.sin(a),
                    drift=1. if fast else .55,sway=8*math.sin(a))
    if row=='notice':
        u=math.sin(math.pi*t)
        return Pose(t,bob=-5*u,bank=-8*u,gesture=.4*u,alarm=u,sway=-6*u)
    if row=='windup':
        u=smoothstep(t)
        return Pose(t,bob=6*u,bank=-16*u,reach=-u,alarm=u,sway=-12*u)
    if row=='attack_side':
        # Contract the main appendage, unfold its hooked terminal digits, then
        # retract. No projected attack volume or baked projectile is implied.
        u=smoothstep(t/.30)*(1-smoothstep((t-.52)/.48))
        pre=1-smoothstep(t/.30)
        return Pose(t,bob=6*pre-4*u,bank=-16*pre+12*u,reach=-pre+1.35*u,alarm=u,sway=10*u-12*pre)
    if row=='hit':
        u=1-smoothstep(t)
        return Pose(t,bob=7*u,bank=-21*u,reach=-.75*u,alarm=u,sway=-16*u)
    if row in ('death','death_idle'):
        u=smoothstep(t) if row=='death' else 1.
        return Pose(t,bob=45*u,bank=-32*u,reach=-.9*u,collapse=u,sway=-8*u)
    return Pose(t)


def shape(c,pts,fill,edge=INK,w=1.3):
    c.spline_polygon(pts,fill,edge,w,steps=6)


def line(c,pts,fill,w=1.1):
    c.spline_line(pts,fill,w,steps=6)


def blend(a,b,t):
    return '#'+''.join(f'{round(int(a[i:i+2],16)*(1-t)+int(b[i:i+2],16)*t):02x}' for i in (1,3,5))


# The mantle is an open C, not a closed ring. Its curve is physically biased
# toward the alien's left and forward. All placements derive from this same
# anatomy in every camera view. The tips and their sensory vanes are distinct.
def spine(t):
    a=math.radians(-53-254*t)
    r=1.-.17*t
    return (53*r*math.cos(a)-7,57*r*math.sin(a)-2,
            -12+12*math.sin(2*a)+6*math.cos(a))


def thickness(t):
    return 1.6+18.5*math.sin(math.pi*t)**.66+3.5*math.sin(2*math.pi*t) + 1.5*math.sin(math.pi*t)*math.sin(20*math.pi*t)


def mantle_art(c,yaw):
    P,_=yaw_camera(yaw,0,depth_to_y=.09)
    # Build the curving cross-section in the view from a spatial centerline;
    # even the profile retains the actual open aperture rather than a disc.
    def center(t):return P(spine(t))
    def local(t,f):
        a=center(max(0.,t-.002));b=center(min(1.,t+.002))
        n=perp(unit(sub(b,a)))
        # positive points inward for this clockwise-on-screen C path
        return add(center(t),mul(n,thickness(t)*f))
    def strip(t0,t1,f0,f1,fill,edge=None,w=1.):
        ts=[t0+(t1-t0)*i/18 for i in range(19)]
        pts=[local(t,f0) for t in ts]+[local(t,f1) for t in reversed(ts)]
        c.poly(pts,fill,edge,w)
    strip(0,1,-1,1,DEEP,INK,2.)
    strip(.012,.98,-.85,.72,DARK)
    strip(.018,.965,-.81,.37,TEAL)
    strip(.028,.947,-.78,-.12,SEA)
    strip(.065,.90,-.73,-.55,MINT)
    strip(.09,.84,-.50,-.31,blend(SEA,MINT,.28))
    strip(.12,.87,.20,.39,blend(DARK,TEAL,.28))
    strip(.045,.93,.52,.83,FLESH_DARK)
    strip(.075,.90,.57,.69,FLESH)
    # Swept lamellar ridges, each tapering into a dark inner groove. The
    # independent shell lobes at the ends articulate; these ridges are fixed
    # surface anatomy, not bolted-on mechanical panels.
    for i in range(10):
        t=.085+i*.079
        pts=[local(t,-.95),local(t+.025,-.58),local(t+.057,.10),local(t+.068,.43)]
        line(c,pts,DEEP,1.25)
        line(c,[local(t+.012,-.89),local(t+.038,-.58),local(t+.069,.10)],MINT,.95)
        # Pale mineralized raised blade along each outer rib.
        shape(c,[local(t-.018,-.76),local(t-.012,-.39),local(t+.030,.08),
                 local(t+.047,-.16),local(t+.025,-.57),local(t+.003,-.90)],
              blend(SEA,PALE,.17+.09*math.sin(i*1.4)),None)
        if 1<=i<=8:
            # Inner-edge living ciliary pores, shaded into the mantle.
            q=local(t+.034,.72)
            # Oval openings run parallel to the local mantle edge.
            d=sub(center(t+.048),center(t+.02)); ang=math.degrees(math.atan2(d[1],d[0]))
            c.oval(q,3.3,1.75,FLESH_DARK,DEEP,.7,angle=ang)
            c.oval(add(q,(-.3,-.6)),1.5,.65,CORAL,None,angle=ang)
    line(c,[local(t/40,-.94) for t in range(3,38)],MINT,1.15)
    line(c,[local(t/40,.90) for t in range(4,36)],VEIN,.95)
    # A series of thin secondary cartilage ridges growing out of the main
    # mineral mantle. The trailing edge is organically scalloped, not a
    # featureless metal arc.
    for t in (.21,.32,.43,.54,.65,.76):
        shape(c,[local(t-.027,-.78),local(t-.012,-1.02),local(t+.009,-1.18),
                 local(t+.044,-1.22),local(t+.068,-.95),local(t+.034,-.81)],
              DARK,INK,.9)
        line(c,[local(t-.008,-1.03),local(t+.018,-1.12),local(t+.041,-1.11)],SEA,.9)
    # Small mineral flecks on the leading side; drawn once per view.
    for t,f in ((.23,-.36),(.34,-.48),(.36,-.32),(.49,-.36),(.51,-.2),(.62,-.45),(.73,-.31)):
        c.oval(local(t,f),1.1,.7,PALE,None)


def vane_art(c,large,far):
    # Flexible terminal fins with a serrated inner edge, not wings or legs.
    L=33. if large else 23.
    w=9. if large else 6.5
    shape(c,[(-3,-3),(-w,6),(-w*1.08,15),(-w*.62,L-5),(0,L+2),
             (1.6,L-5),(w*.56,L-9),(w*.32,L-14),(w*.76,L-19),(3,4)],
          DARK if far else TEAL,INK,1.4)
    shape(c,[(-2,0),(-w*.7,7),(-w*.72,15),(-w*.32,L-5),(0,L-3),(.7,L-12),(w*.27,6)],
          SEA if far else MINT,None)
    shape(c,[(1,3),(w*.52,6),(w*.30,12),(2,L-6),(-.8,L-9),(0,11)],FLESH_DARK,None)
    line(c,[(-w*.62,5),(-w*.66,12),(-w*.42,20),(-.8,L-2)],PALE,.9)
    for k in (7,12,17):
        if k<L-6:line(c,[(-w*.53,k),(0,k+2),(w*.26,k+2)],TEAL,.8)


def bridge_art(c,which,far):
    # A tapering fleshy bridge, stretched along its axis to its living socket.
    # Art length 36; endpoints at 0 and 36. A split tendon is legible in the
    # negative space between the sensory body and the mantle.
    w=4. if which==1 else 3.0
    curve=4.5 if which==1 else -2.5
    shape(c,[(-w,-1),(-w-1+curve*.6,6),(-w*.8+curve,15),(-w*.4+curve*.7,25),(-1.4,37),(1.5,37),
             (w*.6+curve*.7,24),(w+curve,14),(w*.9+curve*.6,6),(w,-1)],FLESH_DARK if far else FLESH,INK,1.0)
    line(c,[(-w*.6,1),(-w*.6+curve*.8,10),(-w*.35+curve*.8,22),(-.65,35)],FLESH if far else FLESH_LITE,1.15)
    line(c,[(w*.48,3),(w*.4+curve,13),(w*.15+curve*.7,24),(.45,35)],VEIN,.75)


def core_art(c,yaw,excited,closed):
    # A fleshy spindle, not a metal sphere. Project the front sensory pits on
    # its rounded surface; at the side only the visible pits survive.
    sn=math.sin(math.radians(yaw))
    x=sn*4
    shape(c,[(-5,-30),(-15,-23),(-20,-9),(-17,11),(-9,24),(1,30),(9,24),
             (17,12),(20,-4),(14,-22),(6,-30)],FLESH_DARK,INK,1.9)
    shape(c,[(-4,-29),(-12,-23),(-16,-8),(-13,9),(-6,22),(2,26),(12,16),
             (17,1),(13,-16),(5,-27)],FLESH,None)
    shape(c,[(-5,-27),(-10,-22),(-12,-8),(-9,5),(-5,12),(1,11),(7,1),(8,-13),(3,-25)],FLESH_LITE,None)
    # Raised vertical fins along the sides of the living body.
    for sign in (-1,1):
        dx=sign*13
        shape(c,[(dx*.65,-24),(dx,-22),(dx*1.4,-9),(dx*1.25,6),(dx*.6,20),
                 (dx*.85,5),(dx*.98,-7),(dx*.60,-19)],DARK,INK,.95)
        line(c,[(dx*.85,-22),(dx*1.19,-9),(dx*1.04,5),(dx*.70,16)],SEA,1.15)
    P,depth=yaw_camera(yaw,0,depth_to_y=.07)
    pits=[]
    # There is no mouth or human eye pair: a triangular cluster of deep
    # dark pear-shaped pits, of different sizes, on the front of the core.
    for lat,y,forward,r in ((-8,-12,13,5.2),(7,-17,12,4.0),(0,-2,17,7.4),(7,10,12,3.5),(-9,7,12,2.3)):
        vis=math.cos(math.radians(yaw+math.degrees(math.atan2(lat,forward))))
        if vis>.10:pits.append((depth((lat,y,forward)),P((lat,y,forward)),r,vis))
    for _,(u,v),r,vis in sorted(pits):
        rx=max(1.5,r*(.45+.55*vis))
        c.oval((u,v),rx+1.9,r+1.6,FLESH_DARK,INK,.65,angle=-sn*10)
        if closed:
            line(c,[(u-rx,v),(u,v+1),(u+rx,v)],DEEP,1.1)
        else:
            c.oval((u,v),rx,r,BLACK,None,angle=-sn*10)
            c.oval((u+.5,v+.8),rx*.52,r*.58,DEEP,None,angle=-sn*10)
            c.oval((u+.7,v+.8),rx*.27,r*.34,IRIS if excited else SEA,None)
            c.oval((u-rx*.32,v-r*.39),rx*.19,r*.20,GLINT,None)
    # Respiratory folds and small luminous pores, not LEDs.
    for i in range(4):
        y=15+i*2.6
        width=7-i*.9
        line(c,[(x-width,y),(x,y+2),(x+width,y-.4)],FLESH_DARK,1.1)
        line(c,[(x-width*.55,y-.6),(x,y+.5),(x+width*.55,y-1)],CORAL,.65)
    for u,v in ((-5,12),(3,17),(-1,24)):
        c.oval((u+x,v),1.05,1.55,PALE if excited else FLESH_LITE,None)


def arm_art(c,L,segment,far):
    # Flattened ribbon muscle with a mineralized leading edge. Taper the
    # upper and lower parts differently, so the manipulation looks organic.
    w=(8.1,5.8,4.5)[segment]
    color=FLESH_DARK if far else FLESH
    shape(c,[(-w,-2),(-w*1.18,L*.2),(-w*.78,L*.58),(-w*.45,L+1),
             (w*.40,L+1),(w*.67,L*.57),(w*.82,L*.18),(w*.6,-2)],color,INK,1.2)
    shape(c,[(-w*.77,0),(-w*.9,L*.23),(-w*.57,L*.63),(-w*.26,L-1),
             (-w*.10,L*.55),(-w*.22,L*.17),(-w*.35,0)],
          FLESH if far else FLESH_LITE,None)
    # Scalloped ridges along the trailing edge of each arm.
    shape(c,[(w*.22,2),(w*.90,3),(w*1.02,L*.25),(w*.75,L*.44),
             (w*.64,L*.37),(w*.58,L*.68),(w*.13,L-1),(w*.17,L*.46)],
          DARK if far else TEAL,INK,.8)
    line(c,[(w*.55,4),(w*.67,L*.21),(w*.49,L*.40),(w*.32,L*.68)],SEA,.9)
    for f in (.27,.48,.70):line(c,[(-w*.61,f*L),(-w*.1,f*L+1),(w*.20,f*L)],FLESH_DARK,.75)
    c.oval((0,L-.8),w*.51,w*.40,FLESH,INK,.7)


def digit_art(c,L,far):
    shape(c,[(-2,-1),(-2.8,L*.26),(-2.2,L*.55),(-.7,L*.82),(1,L+1),(2,L*.80),
             (.4,L*.56),(.8,L*.30),(1.9,0)],FLESH_DARK if far else FLESH,INK,.8)
    line(c,[(-1.4,1),(-1.75,L*.35),(-1.2,L*.63),(.5,L-.8)],FLESH if far else FLESH_LITE,.75)
    shape(c,[(-.8,L*.66),(1.2,L*.7),(2,L*.88),(1,L+1),(.2,L*.83)],PALE if not far else SEA,INK,.65)


def part_between(c,name,a,b,key,art,nominal):
    dx,dy=sub(b,a)
    span=math.hypot(dx,dy)
    with c.part(name,key=key,at=a,degrees=math.degrees(math.atan2(-dx,dy)),scale_y=max(.05,span/nominal)):
        if not c.cached:art(c)


def draw_arm(c,p,center,pitch,yaw,root,name,primary,far):
    # Anatomical roots are projected in object space. Sequential bends carry
    # the palm and separate digits rather than stretching a finished sprite.
    P,_=yaw_camera(yaw,0,depth_to_y=.09)
    a=add(center,rotate_point(P(root),pitch))
    phase=math.tau*p.phase+(0. if primary else 1.8)
    # Side-dependent projected attack; the two roots remain asymmetric.
    facing=math.sin(math.radians(yaw)); side=-1 if primary else 1
    r=p.reach*(1. if primary else .32)
    g=p.gesture*(1. if primary else .65)
    motion=8*math.sin(phase)
    angles=(side*23-12*facing+motion+31*p.drift*facing-28*r*facing-22*g*facing,
            side*39-12*facing+motion*.7+38*p.drift*facing-48*r*facing-38*g*facing,
            -side*18+18*facing+10*math.cos(phase)+32*p.drift*facing-70*r*facing-50*g*facing)
    if not primary:
        angles=(70+motion+15*p.drift*facing,24+motion*.8+23*p.drift*facing,-27+12*math.cos(phase))
    elif r>0:
        # The long manipulator actually reaches toward the other fighter in
        # both facings; do not just bend a right-facing arm by a fixed delta.
        v=smoothstep(r/1.35)
        target=(-76,-98,-92) if yaw>=0 else (76,98,92)
        angles=tuple(a+(b-a)*v for a,b in zip(angles,target))
    lengths=(22.,24.,16.) if primary else (20.,21.,15.)
    for j,(L,angle) in enumerate(zip(lengths,angles)):
        angle=angle*(1-p.collapse)+p.collapse*(40+45*j)*side+pitch
        with c.part(f'{name}_{j}',key=('arm',primary,j,far),at=a,degrees=angle):
            if not c.cached:arm_art(c,L,j,far)
        a=add(a,rotate_point((0,L-1),angle))
    # Three small grasping digits, each bends relative to the final palm.
    with c.part(f'{name}_palm',key=('palm',far),at=a,degrees=angle):
        if not c.cached:
            shape(c,[(-3.3,-5),(-5.4,-.9),(-4.8,4),(0,6.5),(4.8,4.2),(5.0,-.5),(3.2,-4.6)],
                  FLESH_DARK if far else FLESH,INK,1.0)
            shape(c,[(-2.9,-4),(-3.7,-1),(-2.3,3),(0,4),(2.0,2),(1.9,-2)],FLESH if far else FLESH_LITE,None)
    spread=1.+.65*max(0,r)+.5*g-.45*p.collapse
    for k in range(3):
        L=10.+(3 if k==1 else 0)
        q=add(a,rotate_point(((k-1)*3.2,4.),angle))
        d=angle+(k-1)*25*spread-12*side+8*math.sin(phase+k)
        with c.part(f'{name}_digit{k}',key=('digit',L,far),at=q,degrees=d):
            if not c.cached:digit_art(c,L,far)


def filament_art(c,L,far):
    shape(c,[(-2.7,-2),(-3.3,L*.20),(-1.4,L*.55),(0.6,L*.79),(1.5,L+1),
             (2.7,L*.72),(1.2,L*.46),(2.4,L*.16),(2.,-2)],
          FLESH_DARK if far else FLESH,INK,.9)
    line(c,[(-1.5,0),(-2,L*.24),(0,L*.61),(1.4,L-1)],FLESH if far else CORAL,.8)


def core_filaments(c,p,core_at,core_pitch,yaw):
    P,depth=yaw_camera(yaw,0,depth_to_y=.08)
    roots=((-7,20,6),(0,24,11),(8,19,6))
    for k,root in sorted(enumerate(roots),key=lambda a:depth(a[1])):
        a=add(core_at,rotate_point(P(root),core_pitch))
        a0=math.tau*p.phase+k*.8
        far=depth(root)<5
        for j,L in enumerate((12.,11.+(k==1)*4.)):
            angle=(k-1)*24+16*math.sin(a0-j*.9)+core_pitch+34*p.drift*math.sin(math.radians(yaw))+p.collapse*(35+40*j)
            with c.part(f'filament{k}_{j}',key=('filament',L,far),at=a,degrees=angle):
                if not c.cached:filament_art(c,L,far)
            a=add(a,rotate_point((0,L-1),angle))


def render_pose(p,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    P,depth=yaw_camera(yaw,0,depth_to_y=.09)
    f=math.sin(math.radians(yaw))
    center=(CX,GROUND-138+p.bob)
    pitch=p.bank*f+2*math.sin(math.tau*p.phase)
    def place(v):return add(center,rotate_point(P(v),pitch))
    # Render a deep recessed mantle with the core suspended in its aperture.
    # The mantle itself is not a bunch of unattached plates orbiting a ball.
    core_offset=(13+2*math.sin(math.tau*p.phase),-8+p.sway*.24,10.)
    core_at=place(core_offset)
    core_pitch=pitch*.38+p.sway
    # Arms grow from different positions along the shell, not a human torso.
    a=spine(.80);b=spine(.43)
    arm_defs=[('long',(a[0]+6,a[1]+6,a[2]+4),True),('short',(b[0]-12,b[1]+1,b[2]+5),False)]
    for name,root,primary in arm_defs:
        if depth(root)<0:draw_arm(c,p,center,pitch,yaw,root,name,primary,True)
    with c.part('mantle',key=('mantle',round(yaw,4)),at=center,degrees=pitch):
        if not c.cached:mantle_art(c,yaw)
    # Muscular bridges run to the actual shell centerline and the spindle's
    # pivot. They flex when the core sways. Their length is not a second clock.
    for i,(t,end) in enumerate(((.14,(-5,-24)),(.46,(-15,1)),(.81,(-5,23)))):
        a=place(spine(t));b=add(core_at,rotate_point(end,core_pitch))
        far=depth(spine(t))<0
        part_between(c,f'bridge{i}',a,b,('bridge',i,far),lambda q:bridge_art(q,i,far),36.)
    core_filaments(c,p,core_at,core_pitch,yaw)
    with c.part('sensory_core',key=('core',round(yaw,4),p.alarm>.35 or p.gesture>.5,p.collapse>.7),at=core_at,degrees=core_pitch):
        if not c.cached:core_art(c,yaw,p.alarm>.35 or p.gesture>.5,p.collapse>.7)
    for name,root,primary in arm_defs:
        if depth(root)>=0:draw_arm(c,p,center,pitch,yaw,root,name,primary,False)
    # The two anatomical ends have distinct vanes and independently curl.
    for i,(t,large) in enumerate(((.0,True),(1.,False))):
        a=place(spine(t)); phase=math.tau*p.phase+i*1.8
        # Tip vanes extend away from the shell rather than dangling below it.
        angle=(-127 if large else -49)+18*f+8*math.sin(phase)+p.gesture*20+p.collapse*75+pitch
        with c.part(f'vane{i}',key=('vane',large,depth(spine(t))<0),at=a,degrees=angle):
            if not c.cached:vane_art(c,large,depth(spine(t))<0)
    if p.collapse:
        # A collapsing body cannot pass below the authored floor. Use the
        # scene's existing visible-bound measurement; do not crop a limb.
        bounds=c.visible_y_bounds()
        if bounds is not None and bounds[1]>=GROUND*c.s:c.align_ground(GROUND)
        if p.collapse>.999:c.align_ground(GROUND)
    return c.finish()


def render_frame(row,i,n):
    left=row in MIRROR_OF
    base=MIRROR_OF.get(row,row)
    t=frame_phase(i,n,base in LOOPS)
    yaw=(-SIDE_YAW+2*SIDE_YAW*i/max(1,n-1)) if base=='turnaround' else (-SIDE_YAW if left else SIDE_YAW)
    return render_pose(pose(base,t),yaw)


def render(out_dir,**opts):
    del opts
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    out=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        pose_bodies='authored',animation_key_map={r:r for r,_,_ in BASE_ROWS},
        mirror_of=MIRROR_OF,parts=True,frame_transform_out=transform,tween_rows=TWEENS,
        row_looping={r:r in LOOPS for r,_,_ in BASE_ROWS})
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,out,transform,out_dir,
                                tween_rows=TWEENS,require_parts=True)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
