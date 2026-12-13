"""Civilian service robots: shared projected chassis and jointed parts.

These are manufactured machines, not variants of Scout. A role's objective
is authoring intent; this module publishes art, not an AI policy.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path
from types import SimpleNamespace

from ...authoring.part_scene import PartScene
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.skeleton import two_bone_ik_points
from ...chargen.geometry import View, hull
from ...core.measure import body_metrics_for_box
from ._robot_defense import ATTACK_ROW, defense_preset, melee_binding, strike_pose

INK = '#222b3a'
DARK = '#303946'
STEEL = '#728396'
LIGHT = '#b4c5d3'
GLASS = '#172c3c'
FRAME_SIZE = (128, 144)
GROUND = 136.
YAW = 48.
TURN_YAWS = (48., 36., 24., 12., 0., -12., -24., -36., -48.)
ROWS_BASE = [('idle', 6, 150), ('walk', 10, 95), ('talk', 6, 120),
             ('interact', 8, 115), ATTACK_ROW, ('hit', 4, 85), ('death', 6, 140),
             ('turnaround', len(TURN_YAWS), 50)]
MIRROR_OF = {row+'~mirrored': row for row, _, _ in ROWS_BASE}
ROWS = ROWS_BASE + [(row+'~mirrored', n, ms) for row, n, ms in ROWS_BASE]
LOOPS = {'idle', 'walk', 'talk'}
TWEENS = [row for row, _, _ in ROWS if MIRROR_OF.get(row, row) in LOOPS]


@dataclass(frozen=True)
class Robot:
    target: str
    name: str
    role: str
    objective: str
    paint: str
    shade: str
    highlight: str
    lamp: str
    body: tuple[float, float, float]
    head: tuple[float, float, float]
    base: str
    feature: str

    @property
    def context(self):
        return SimpleNamespace(TARGET_NAME=self.target, FRAME_SIZE=FRAME_SIZE, GROUND=GROUND)


ROBOTS = (
    Robot('robot_tally', 'Tally', 'Shopkeeper', 'Complete accurate, authorized transactions and maintain stock records.',
          '#d4b795', '#92775c', '#fff0cb', '#a8f4a5', (45, 34, 33), (41, 24, 29), 'feet', 'register'),
    Robot('robot_dispatch', 'Dispatch', 'Courier', 'Deliver assigned consignments to their designated recipients.',
          '#df8b36', '#94532b', '#ffca72', '#a6f1f8', (33, 45, 31), (27, 22, 24), 'feet', 'parcel'),
    Robot('robot_patch', 'Patch', 'Maintenance', 'Restore designated equipment to operational tolerances.',
          '#6f9d75', '#41684f', '#b9d7a5', '#ffc75d', (43, 32, 34), (30, 29, 30), 'tracks', 'repair'),
    Robot('robot_sweep', 'Sweep', 'Sanitation', 'Remove debris from assigned public surfaces and deposit it at collection points.',
          '#57aab5', '#326a80', '#b2e5e3', '#f9da85', (54, 32, 40), (40, 16, 29), 'wheels', 'brush'),
)


def tint(color, factor):
    rgb = bytes.fromhex(color[1:])
    return '#'+''.join(f'{max(0,min(255,round(x*factor))):02x}' for x in rgb)


def prism(c, v, w, h, d, colors, bevel=3.):
    """An eight-sided plate extrusion; all surfaces share object-space yaw."""
    x,y,z = w/2,h/2,d/2
    b=min(bevel,x*.4,y*.4)
    ring=[(-x+b,-y),(x-b,-y),(x,-y+b),(x,y-b),(x-b,y),(-x+b,y),(-x,y-b),(-x,-y+b)]
    verts=[(a,b,s*z) for a,b in ring for s in (-1,1)]
    c.poly(hull(v.project(q) for q in verts),colors[1],INK,1.5)
    # Each edge's outward normal is (dy,-dx) for this clockwise ring.
    faces=[]
    for i,(a,b) in enumerate(ring):
        e,f=ring[(i+1)%len(ring)]
        normal=(f-b,a-e,0)
        if normal[1]<-1e-6 or v.depth(normal)>1e-6:
            if normal[1]>1e-6: continue
            col=colors[2] if normal[1]<-1e-6 else colors[1]
            faces.append(([(a,b,-z),(e,f,-z),(e,f,z),(a,b,z)],col))
    for sign in (-1,1):
        if v.depth((0,0,sign))>1e-6:
            faces.append(([(a,b,sign*z) for a,b in ring],colors[0] if sign>0 else colors[1]))
    for points,col in faces:
        c.poly([v.project(q) for q in points],col,INK,.8)


def rect(c,v,z,x0,y0,x1,y1,fill,edge=INK,w=.8):
    c.poly([v.project((x,y,z)) for x,y in [(x0,y0),(x1,y0),(x1,y1),(x0,y1)]],fill,edge,w)


def stroke(c,v,z,points,col,w=1.):
    c.line([v.project((x,y,z)) for x,y in points],col,w)


def front_disc(c,v,z,x,y,r,col,edge=INK):
    c.poly([v.project((x+r*math.cos(i*math.tau/28),y+r*math.sin(i*math.tau/28),z)) for i in range(28)],col,edge,.8)


def front_visible(v):
    return v.depth((0,0,1)) > .035


def head_art(c,v,r,power,blink,signal):
    w,h,d=r.head; z=d/2+.15
    if r.feature=='repair':
        # Swivelling sensor in a round gimbal, distinct from a monitor head.
        c.oval((0,0),w*.50,h*.49,r.shade,INK,1.4)
        c.oval((-w*.05,-h*.08),w*.43,h*.40,r.paint,INK,.7)
        c.oval((-w*.16,-h*.30),w*.19,h*.08,r.highlight,None)
        if front_visible(v):
            # The lens is a front-facing disc on its actual projected socket.
            front_disc(c,v,z,0,0,10,DARK)
            front_disc(c,v,z+.5,0,0,7.6,STEEL)
            front_disc(c,v,z+1,0,0,5.5,GLASS)
            front_disc(c,v,z+1.3,0,0,3.8,tint(r.lamp,.25+.75*power),None)
            if power>.4: front_disc(c,v,z+1.5,-1.1,-1.5,1.2,'#fff3cf',None)
        return
    prism(c,v,w,h,d,(r.paint,r.shade,r.highlight),5 if r.feature=='brush' else 3)
    if front_visible(v):
        rect(c,v,z,-w*.40,-h*.28,w*.40,h*.23,GLASS)
        stroke(c,v,z+.1,[(-w*.34,-h*.23),(w*.34,-h*.23)],STEEL,.7)
        lamp=tint(r.lamp,.25+.75*power)
        eh=.65 if blink else h*.13
        for sign in (-1,1):
            x=sign*w*.18
            rect(c,v,z+.2,x-w*.067,-eh,x+w*.067,eh,lamp,None)
            if not blink and power>.5:
                rect(c,v,z+.3,x-w*.04,-eh*.7,x-w*.006,-eh*.25,'#f1ffff',None)
        stroke(c,v,z+.15,[(-w*.14,h*.36),(0,h*.36+signal),(w*.14,h*.36)],DARK,1.15)
    # Rear service plate and two ventilation slots.
    if v.depth((0,0,-1))>.035:
        z=-d/2-.2
        rect(c,v,z,-w*.24,-h*.24,w*.24,h*.24,DARK)
        for y in (-3,0,3): stroke(c,v,z-.1,[(-w*.18,y),(w*.18,y)],STEEL,.7)


def torso_art(c,v,r):
    w,h,d=r.body
    prism(c,v,w,h,d,(r.paint,r.shade,r.highlight),8 if r.feature=='brush' else 3.5)
    # Recessed side access plates are painted in object space, not decals
    # facing the camera. These become visible during the turn.
    for sign in (-1,1):
        if v.depth((sign,0,0))<=.035: continue
        def pt(y,z):return v.project((sign*(w/2+.1),y,z))
        c.poly([pt(-h*.25,-d*.30),pt(-h*.25,d*.30),pt(h*.23,d*.30),pt(h*.23,-d*.30)],r.shade,INK,.8)
        if r.feature=='parcel':
            c.poly([pt(-h*.19,-3),pt(-h*.19,3),pt(h*.17,3),pt(h*.17,-3)],'#ecc178',INK,.7)
        else:
            for y in (-h*.10,0,h*.10):c.line([pt(y,-d*.19),pt(y,d*.19)],DARK,1.)
    z=d/2+.15
    if front_visible(v):
        if r.feature=='register':
            # Dark receipt aperture, keypad, and pull-out till.
            rect(c,v,z,-w*.39,-h*.32,w*.39,-h*.10,'#65494a')
            rect(c,v,z,-w*.32,-h*.24,-w*.02,-h*.14,'#afdfbc')
            for a in (0.10,.22,.34):
                for b in (-.26,-.15): rect(c,v,z+.1,w*a-1.3,h*b-1.1,w*a+1.3,h*b+1.1,'#ffe8c9',None)
            rect(c,v,z,-w*.40,h*.02,w*.40,h*.34,'#805553')
            rect(c,v,z+.1,-w*.36,h*.06,w*.36,h*.25,'#b77b68')
            rect(c,v,z+.2,-5,h*.15,5,h*.21,GLASS,None)
        elif r.feature=='parcel':
            rect(c,v,z,-w*.39,-h*.37,w*.39,h*.33,'#a95f2c')
            rect(c,v,z+.1,-w*.33,-h*.31,w*.33,h*.27,DARK)
            # A consignment is visible in the compartment when the hatch opens.
            rect(c,v,z+.2,-7,-8,7,8,'#d6ac72')
            rect(c,v,z+.3,-2,-8,2,8,'#f6dda8',None)
        elif r.feature=='repair':
            rect(c,v,z,-w*.38,-h*.35,w*.38,h*.26,'#344f48')
            # Tool-compartment doors and large bolt emblem.
            rect(c,v,z+.1,-w*.33,-h*.29,-2,h*.20,'#819f7b')
            rect(c,v,z+.1,2,-h*.29,w*.33,h*.20,'#819f7b')
            front_disc(c,v,z+.2,0,-3,6,'#d5d5b6')
            front_disc(c,v,z+.3,0,-3,2.4,DARK)
            stroke(c,v,z+.2,[(-w*.28,h*.35),(w*.28,h*.35)],r.highlight,1.4)
        else:
            # A translucent debris chamber and curved bumper strip.
            rect(c,v,z,-w*.38,-h*.27,w*.38,h*.20,'#286478')
            rect(c,v,z+.1,-w*.32,-h*.22,w*.32,h*.12,'#76bdc3')
            for j,(a,b) in enumerate([(-12,0),(-4,-4),(4,2),(12,-1)]):
                front_disc(c,v,z+.15,a,b,2.1,('#416575','#b7a27d')[j%2],None)
            rect(c,v,z+.1,-w*.42,h*.26,w*.42,h*.41,DARK)
            stroke(c,v,z+.2,[(-w*.35,h*.3),(w*.35,h*.3)],r.highlight,1.)
    if v.depth((0,0,-1))>.035:
        z=-d/2-.15
        rect(c,v,z,-w*.32,-h*.32,w*.32,h*.28,DARK)
        rect(c,v,z-.1,-w*.25,-h*.25,w*.25,h*.21,r.shade)
        for y in (-4,1,6): stroke(c,v,z-.2,[(-w*.18,y),(w*.18,y)],DARK,1.2)


def cargo_door(c,v,r,work):
    """A single physical hatch hinged on the robot's right edge."""
    w,h,_=r.body
    angle=math.radians(95*work)
    def p(x,y,offset=0.):
        return v.project((x*math.cos(angle)-offset*math.sin(angle),y,
                          x*math.sin(angle)+offset*math.cos(angle)))
    span=w*.66
    def panel(x0,y0,x1,y1,col,offset=0.,edge=INK):
        c.poly([p(x,y,offset) for x,y in ((x0,y0),(x1,y0),(x1,y1),(x0,y1))],col,edge,.8)
    panel(0,-h*.31,span,h*.27,'#efb95c')
    if v.depth((-math.sin(angle),0,math.cos(angle)))>0:
        panel(span*.5-9,-7,span*.5+9,6,'#ffeac0',.15)
        c.line([p(span*.5-9,-7,.25),p(span*.5,1,.25),p(span*.5+9,-7,.25)],'#a66b39',1.15)
        panel(span*.5-4,h*.17,span*.5+4,h*.24,DARK,.25,None)
    else:
        panel(2,-h*.25,span-2,h*.20,'#a95f2c',-.1)


def segment(c,name,a,b,width,color):
    dx,dy=b[0]-a[0],b[1]-a[1]
    length=max(1.,math.hypot(dx,dy)); half=length/2
    angle=math.degrees(math.atan2(dy,dx))
    with c.part(name,at=((a[0]+b[0])/2,(a[1]+b[1])/2),degrees=angle,key=('piston',round(length,3),width,color)):
        c.poly([(-half,-width),(half,-width*.72),(half,width*.72),(-half,width)],color,INK,1.)
        c.line([(-half+1,-width*.55),(half-1,-width*.38)],LIGHT,.8)


def joint(c,name,at,r):
    with c.part(name,at=at,key=('joint',r)):
        c.disk((0,0),r,DARK,INK,.9)
        c.disk((0,0),r*.63,STEEL,INK,.55)
        c.line([(-r*.3,-r*.25),(r*.25,-r*.25)],LIGHT,.7)


def wheel(c,v,radius,width,phase,tracked=False):
    # Side-plane wheel or track, with mechanically attached moving tread marks.
    depth=max(.2,abs(v.s)); span=width*(1-depth)+radius*depth
    if tracked:
        c.oval((0,0),span*1.45,radius,DARK,INK,1.2)
        for offset in (-span*.62,span*.62):
            c.oval((offset,0),span*.46,radius*.67,STEEL,INK,.8)
            c.oval((offset,0),span*.24,radius*.34,DARK,INK,.6)
        for k in range(5):
            x=-span+(k+phase%1)*span*2/5
            c.line([(x,-radius*.84),(x+2,-radius*.66)],LIGHT,.8)
    else:
        c.oval((0,0),span,radius,DARK,INK,1.2)
        c.oval((0,0),span*.58,radius*.62,STEEL,INK,.8)
        for k in range(3):
            a=math.tau*(k/3+phase)
            c.line([(0,0),(span*.52*math.cos(a),radius*.53*math.sin(a))],DARK,1.1)
        c.disk((0,0),2,LIGHT,INK,.6)


def metadata(r):
    return {'actor': {'character_id': 'npc_'+r.target, 'display_name': r.name},
            'body': {'body_plan': 'Biped' if r.base=='feet' else 'Wheeled',
                     'body_kind': 'Standard', 'mass_class': 'Small', 'locomotion_hint': 'Walk',
                     'traits': ['machine','service_robot',r.feature]},
            'visual': {'default_pose': 'idle', 'portrait': {'animation':'idle','frame':0}},
            'tags':['townsfolk','machine','peaceful','service_robot'],
            'authoring_description':f'{r.role} robot. Proposed objective: {r.objective}',
            'actions':{'default_preset':defense_preset(r.target,'service_robot')},
            'animation_bindings':{'action.melee.primary':melee_binding(r.target), **{key:{'animation':row,'events':[]} for key,row in (
                ('default','idle'),('locomotion.walk','walk'),('locomotion.turnaround','turnaround'),
                ('interaction.talk','talk'),('interaction.use','interact'),('combat.hurt','hit'),('combat.death','death'))}}}


TRACK_PARENTS={'head':'torso','neck':'torso','receipt':'head','beacon':'head','brush_left':'torso','brush_right':'torso'}
for label in ('left','right'):
    for upper,j,lower,end in [('upper_arm','elbow','forearm','hand'),('thigh','knee','shin','foot')]:
        TRACK_PARENTS.update({f'{label}_{upper}':'torso', f'{label}_{j}':f'{label}_{upper}',
                              f'{label}_{lower}':f'{label}_{j}', f'{label}_{end}':f'{label}_{lower}'})
    TRACK_PARENTS[label+'_shoulder']='torso'
    TRACK_PARENTS[label+'_wheel']='torso'


def view_frame(r, row='idle', i=0, n=6, yaw=0.):
    t=i/max(1,n if row in LOOPS else n-1)
    a=math.tau*t
    strike=strike_pose(row,t)
    gesture=math.sin(math.pi*t)**2 if row in ('interact','talk') else 0.
    work=gesture if row=='interact' else 0.
    hit=math.sin(math.pi*t) if row=='hit' else 0.
    dead=t*t*(3-2*t) if row=='death' else 0.
    stride=1. if row=='walk' else 0.
    bob=.65*math.sin(a) if row=='idle' else -1.3*abs(math.sin(a))*stride
    tilt=-8*hit+13*dead+1.8*math.sin(a)*stride
    tilt+=math.sin(math.radians(yaw))*(10*strike.extension-5*strike.windup)
    power=max(0.,1-.75*hit-dead)
    blink=(row=='idle' and i==4) or hit>.5 or dead>.7
    v=View('service_robot',yaw,'Service robot',pitch=8.)
    c=PartScene(r.context,subpixel=True)
    w,h,d=r.body; hw,hh,hd=r.head
    center=(64.,GROUND-(h/2+(32. if r.base=='feet' else 14.))+bob+6*dead)
    rad=math.radians(tilt)
    def body(q):
        x,y=v.project(q)
        return (center[0]+x*math.cos(rad)-y*math.sin(rad),center[1]+x*math.sin(rad)+y*math.cos(rad))
    key=round(yaw,3)
    def part(name,point,draw,cache):
        with c.part(name,at=body(point),degrees=tilt,key=cache):
            if not c.cached: draw(c)
    def chain(root,offset,lengths,bend):
        lateral,drop,forward=offset
        reach=max(.001,math.hypot(lateral,forward))
        joint_,end=two_bone_ik_points((0.,0.),(reach,drop),*lengths,bend=bend,fold_margin=.4,extension_margin=.6)
        def q(p): return (root[0]+p[0]*lateral/reach,root[1]+p[1],root[2]+p[0]*forward/reach)
        return q(joint_),q(end)
    def base(sign):
        label='left' if sign>0 else 'right'
        if r.base=='feet':
            step=stride*math.sin(a+(math.pi if sign>0 else 0.))
            # Feet sweep rearward when planted and forward while raised.
            lift=7*stride*max(0.,math.cos(a+(math.pi if sign>0 else 0.)))
            hip=(sign*w*.25,h/2-1,0.)
            k,ankle=chain(hip,(sign*1.5,27-lift-bob-6*dead,2+8*step),(15.,15.),-1.)
            p,q,s=map(body,(hip,k,ankle))
            segment(c,label+'_thigh',p,q,4.6,r.shade);joint(c,label+'_knee',q,3.5)
            segment(c,label+'_shin',q,s,4.1,STEEL)
            part(label+'_foot',(ankle[0],ankle[1]+3,ankle[2]+3),lambda c:prism(c,v,13,8,19,(r.paint,r.shade,r.highlight),2),('foot',key))
        else:
            part(label+'_wheel',(sign*w*.42,h/2+5,0),lambda c:wheel(c,v,10 if r.base=='tracks' else 9,5,t if stride else 0.,r.base=='tracks'),('wheel',key,r.base,round(t,3) if stride else 0.))
    def arm(sign):
        if r.feature=='brush':return
        label='left' if sign>0 else 'right'
        shoulder=(sign*(w/2+1),-h*.31,0.)
        active_sign=1 if r.feature=='parcel' else -1
        g=gesture if sign==active_sign else 0.
        lateral,drop,forward=sign*(5+4*g),24-13*g,5+12*g
        if row==ATTACK_ROW[0] and sign==active_sign:
            # Retract the gripper/spanner, then extend it along actor-forward.
            lateral=sign*(5+2*strike.windup-2*strike.extension)
            drop=24-13*strike.extension-9*strike.windup
            forward=5-13*strike.windup+21*strike.extension
        elbow,hand=chain(shoulder,(lateral,drop,forward),(13.,14.),1.)
        p,q,s=map(body,(shoulder,elbow,hand))
        joint(c,label+'_shoulder',p,5.)
        segment(c,label+'_upper_arm',p,q,3.7,r.shade);joint(c,label+'_elbow',q,3.)
        segment(c,label+'_forearm',q,s,3.9,r.paint)
        def claw(c):
            # Right-hand service spanner is intrinsic to Patch, not mirrored.
            if r.feature=='repair' and sign<0:
                c.poly([(-3,-3),(3,-3),(3,4),(6,7),(4,12),(1,10),(1,7),(-1,7),(-1,10),(-4,12),(-6,7),(-3,4)],LIGHT,INK,1.)
            else:
                c.poly([(-4,-4),(4,-4),(5,3),(4,7),(1,7),(1,3),(-1,3),(-1,7),(-4,7),(-5,3)],STEEL,INK,1.)
        part(label+'_hand',hand,claw,('hand',r.feature,sign))
    signs=sorted((-1,1),key=lambda s:v.depth((s,0,0)))
    base(signs[0]);base(signs[1]);arm(signs[0])
    part('torso',(0,0,0),lambda c:torso_art(c,v,r),('torso',key))
    if r.feature=='parcel' and front_visible(v):
        part('cargo_door',(-w*.33,0,d/2+.4),lambda c:cargo_door(c,v,r,work),('cargo_door',key,round(work,3)))
    if r.feature!='brush':
        part('neck',(0,-h/2-3,0),lambda c:prism(c,v,14,8,13,(STEEL,DARK,LIGHT),1.5),('neck',key))
    head=(0,-h/2-hh/2-(0 if r.feature=='brush' else 5),0)
    part('head',head,lambda c:head_art(c,v,r,power,blink,gesture*2),('head',key,round(power,3),blink,round(gesture,3)))
    if r.feature=='register':
        # Receipt rolls from a top-mounted slot. Paper is a separate moving part.
        part('receipt',(0,head[1]-hh/2-2,0),lambda c:prism(c,v,22,4,10,('#785854','#4c3a40','#bc8b77'),1),('slot',key))
        def paper(c):
            ext=7+8*work
            c.poly([v.project(q) for q in [(-7,0,0),(7,0,0),(7,-ext,-2),(-7,-ext,-2)]],'#fff3d4',INK,.8)
            for k in range(2):stroke(c,v,0,[(-4,-3-k*2),(3,-3-k*2)],'#ad9072',.65)
        part('paper',(0,head[1]-hh/2-4,0),paper,('paper',key,round(work,3)))
    if r.feature in ('parcel','brush'):
        def beacon(c):
            c.poly([(-4,0),(4,0),(3,-6),(-3,-6)],STEEL,INK,.8)
            c.oval((0,-7),3.2,3.4,tint(r.lamp,.35+.65*power),INK,.7)
        part('beacon',(0,head[1]-hh/2,0),beacon,('beacon',round(power,3)))
    arm(signs[1])
    if r.feature=='brush':
        for sign,label in ((-1,'right'),(1,'left')):
            def brush(c):
                # Bristles rotate in a horizontal plane below the bumper.
                phase=t if stride or work or row==ATTACK_ROW[0] else 0.
                pts=[v.project((rr*math.cos(j*math.tau/24+phase*math.tau),0,rr*math.sin(j*math.tau/24+phase*math.tau))) for j in range(24) for rr in (11 if j%2==0 else 9,)]
                c.poly(pts,'#a89263',INK,.85)
                for j in range(0,24,2):
                    x,y=pts[j];c.line([(x,y),(x,y+3)],'#796a4e',1.1)
                c.oval((0,-1),5,2.5,STEEL,INK,.6)
            part('brush_'+label,(sign*w*(.32+.11*strike.extension),h/2+8,d/2-2+10*strike.extension-3*strike.windup),brush,('brush',key,round(t,3) if stride or work or row==ATTACK_ROW[0] else 0.))
    return c.finish(ground_lock=True)


def _render_frame(r,row,i,n):
    source=MIRROR_OF.get(row,row)
    if source=='turnaround': yaw=TURN_YAWS[n-1-i if row in MIRROR_OF else i]
    else: yaw=-YAW if row in MIRROR_OF else YAW
    return view_frame(r,source,i,n,yaw)


def render_robot(r,out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    def frame(row,i,n): return _render_frame(r,row,i,n)
    # Mechanical bounding box measured from the same idle art, not every gesture.
    box=view_frame(r,yaw=YAW).getbbox()
    parents={k:v for k,v in TRACK_PARENTS.items() if not (
        (r.feature=='brush' and (k=='neck' or any(k.endswith('_'+s) for s in ('upper_arm','elbow','forearm','hand','shoulder')))) or
        (r.base!='feet' and any(k.endswith('_'+s) for s in ('thigh','knee','shin','foot'))) or
        (r.base=='feet' and k.endswith('_wheel')) or
        (r.feature!='brush' and k.startswith('brush_')) or
        (r.feature!='register' and k=='receipt') or
        (r.feature not in ('parcel','brush') and k=='beacon'))}
    if r.feature=='register': parents['paper']='receipt'
    if r.feature=='parcel': parents['cargo_door']='torso'
    outputs=build_sheet(target=r.target,rows=ROWS,render_fn=frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=metadata(r),sits_on_ground=True,
        body_metrics_fn=lambda w,h:body_metrics_for_box(box,w,h),
        animation_key_map={row:row for row,_,_ in ROWS_BASE},mirror_of=MIRROR_OF,
        parts=True,frame_transform_out=transform,track_parents=parents,tween_rows=TWEENS)
    parts=publish_rig_flipbook(r.target,ROWS,frame,outputs,transform,out_dir,tween_rows=TWEENS,track_parents=parents)
    return [Path(outputs[k]) for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


def _target(r):
    def render(out_dir,**opts): return render_robot(r,out_dir,**opts)
    return {'render':render,'actor_metadata':metadata(r)}


TARGETS={r.target:_target(r) for r in ROBOTS}
