"""Monty Carlo's prize convertible, and the artwork for A NEW CAR.

A single projected mid-century roadster: four physical wheels, a sprung
chassis, cockpit and removable gift bow. Combat animates the headlamp eyes and grille, suspension and damage.
The ordinary prize and prop have no face. Movement and damage belong to the game.
"""
from __future__ import annotations
from dataclasses import dataclass, replace
import math
from pathlib import Path
import sys

from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...chargen.geometry import View, hull
from ...core.measure import body_metrics_for_box
from ...authoring.part_scene import PartScene
from ...authoring.rig import smoothstep as smooth, smooth_track as track
from ...authoring.fx_motion import Billow, Effect

TARGET_NAME = 'math_show_car'
# Preserve the existing frame and ground anchor.
FRAME_SIZE = (420, 212)
GROUND = 199.
# Preserve the published body scale and feet anchor. This box reserves the
# windshield and suspension pose envelope, not the width of smoke or bow.
BODY_BOX = (5, 71, 415, 202)
# Yaw shows the end of the car without lifting the camera above the floor.
# Use the same level projection for the wheels, body and props.
CAMERA_PITCH = 0.
SIDE_YAW = 80.
BOSS_YAW = 72.
TURN_YAWS = tuple(SIDE_YAW*(1-i/6) for i in range(13))
BASE_ROWS = [('idle',12,110),('walk',12,55),('turnaround',13,40),
             ('notice',8,80),('boss_idle',12,110),('boss_turnaround',13,40),
             ('windup',18,50),('attack_side',12,50),('recover',16,50),
             ('brake',12,50),('hit',6,45),('donut',24,55),
             ('death',16,85),('death_idle',12,110),
             # The fight's own motion: a charge held at speed, the spring tell
             # and pop of the enrage, and the flight out of a portal.
             ('boss_drive',8,45),('spring_coil',10,50),('spring_jump',8,40),
             ('airborne',8,70)]
# Persistent condition is selected by the encounter, not inferred from time
# or baked into the normal prize. All playable boss phases have variants.
DAMAGE_LEVELS = {'_damaged': .38, '_critical': .72}
BOSS_ROWS = {'boss_idle','boss_turnaround','windup','attack_side','recover','brake','hit','donut',
             'boss_drive','spring_coil','spring_jump','airborne'}
BASE_ROWS += [(r+suffix,n,ms) for r,n,ms in BASE_ROWS if r in BOSS_ROWS
              for suffix in DAMAGE_LEVELS]
MIRROR_OF = {row+'~mirrored':row for row,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(r+'~mirrored',n,ms) for r,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','boss_idle','death_idle','donut','boss_drive','airborne'}

def split_condition(row):
    for suffix,damage in DAMAGE_LEVELS.items():
        if row.endswith(suffix): return row[:-len(suffix)],damage
    return row,0.

# The projected donut is sampled (not interpolated as a flat image).
TWEENS = [r for r,_,_ in ROWS if split_condition(MIRROR_OF.get(r,r))[0]
          in {'idle','walk','boss_idle','death_idle'}]
INK='#321b24'; RED='#bb2836'; DARK='#671b2b'; MID='#941e31'; LIGHT='#e34b47'; HI='#ff9580'
CHROME='#c5ccd0'; STEEL='#717f8b'; WHITE='#fff7e7'; BLACK='#24212b'; RUBBER='#34343f'
CREAM='#f2deb4'; LEATHER='#bd9872'; GLASS='#8cbac7'; GLASS_DARK='#4b7184'; GOLD='#dfad42'; GOLD_DARK='#91601c'; GOLD_HI='#ffe7a2'
AXLES=(-105.,112.); HALF_TRACK=54.; RADIUS=27.
TRACK_PARENTS={'body_skin':'chassis','cockpit':'chassis','rear_deck':'chassis','hood':'chassis','ribbon':'chassis','bow':'chassis',
               'lamp_left':'chassis','lamp_right':'chassis','grille_expression':'chassis',
               'tail_left':'chassis','tail_right':'chassis','damage':'chassis','steam':'chassis'}
for end in ('rear','front'):
    for side in ('left','right'):
        TRACK_PARENTS[f'{end}_{side}_hub']=f'{end}_{side}_tire'

ACTOR_METADATA={
    'actor':{'character_id':TARGET_NAME,'display_name':'The Car'},
    'body':{'body_plan':'vehicle','body_kind':'Wide','mass_class':'Medium','traits':['vehicle','car','prize','game_show'],'locomotion_hint':'Walk'},
    'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
    'tags':['art','vehicle','prize'],
    'authoring_description': 'A fictional 1950s red convertible, with whitewall tires, chrome brightwork, cream upholstery and an optional gold prize bow. The game-show reveal borrows the prize-car convention; the hostile car and its attacks are invented. The same physical car serves both the ordinary prize and boss artwork.',
    'animation_bindings':{k:{'animation':v,'events':[]} for k,v in {
        'default':'idle','locomotion.walk':'walk','locomotion.turnaround':'turnaround',
        'combat.hurt':'hit','combat.death':'death','action.melee.primary':'attack_side'}.items()},
}

@dataclass(frozen=True)
class Pose:
    lift:float=0.
    tilt:float=0.
    roll:float=0.
    flat:float=0.
    lamp:float=0.
    smoke:float=0.
    damage:float=0.
    hood:float=0.
    ribbon:float=0.
    phase:float=0.
    face:float=0.       # 0: ordinary automotive lamps, 1: expressive optics
    squint:float=0.     # positive: angry brows, negative: worried brows
    blink:float=0.
    gaze:float=0.
    mouth:float=0.      # negative: clenched, positive: open/worried
    rear_roll:float|None=None
    steer:float=0.
    burnout:float=0.
    rev:float=0.
    spring:float=0.     # px the wheels hang below the chassis on coil springs



def pose(row,i,n):
    row,condition=split_condition(row)
    q=_pose(row,i,n)
    if condition:
        # Mechanical wear persists during every boss action. No flat tires
        # before defeat, and critical damage adds a small hood gap and steam.
        q=replace(q,damage=condition,hood=.19 if condition>.6 else 0.,
                  squint=q.squint-.18*condition,
                  blink=max(q.blink,.15*condition),
                  smoke=max(q.smoke,.23 if condition>.6 else 0.))
    return q


def _pose(row,i,n):
    t=i/max(1,n if row in LOOPS else n-1); a=math.tau*t
    if row=='idle': return Pose(ribbon=.7*math.sin(a),phase=t)
    if row=='walk': return Pose(lift=.7*math.sin(2*a),roll=360*t,ribbon=1.2*math.sin(a),phase=t)
    if row=='turnaround': return Pose()
    if row=='notice':
        wake=smooth(t)
        return Pose(face=wake,lamp=wake,lift=1.4*math.sin(4*a)*wake,
                    squint=.55*wake,mouth=-.3*wake,gaze=.3*wake,phase=t)
    if row=='boss_idle':
        blink=math.sin(math.pi*(t-.66)/.20)**2 if .66<t<.86 else 0.
        return Pose(face=1,lamp=.75,lift=.65*math.sin(2*a),squint=.18,
                    blink=blink,gaze=.35*math.sin(a),mouth=-.1,phase=t)
    if row=='boss_turnaround':
        return Pose(face=1,lamp=.8,squint=.38,gaze=.6*math.cos(math.pi*t),phase=t)
    if row=='windup':
        # Two distinct throttle blips, then a sustained high-RPM hold.
        rev=track(t,[(0,.12),(.16,.68),(.28,.24),(.46,.91),(.56,.46),(.76,1),(1,1)])
        squat=track(t,[(0,0),(.16,1),(.28,.25),(.46,1),(.56,.45),(.80,1),(1,1)])
        shake=math.sin(math.tau*(3*t+4*t*t))*rev
        return Pose(lift=-1.5*squat+1.6*shake,tilt=-2.7*squat+.30*shake,
                    roll=0.,rear_roll=1260*t*t,lamp=.85+.15*rev,
                    smoke=track(t,[(0,0),(.16,.24),(.28,.13),(.46,.55),(.56,.43),(.80,1),(1,1)]),burnout=rev,ribbon=-4*rev,
                    face=1,squint=.35+.65*rev,gaze=.65,mouth=-.5-.45*rev,rev=rev,phase=t)
    if row=='attack_side':
        return Pose(lift=track(t,[(0,-1.5),(.20,3),(.70,1),(1,-1)]),
                    tilt=track(t,[(0,-2.7),(.20,-3.3),(.8,-.2),(1,2)]),
                    roll=720*t, rear_roll=1260+720*t,lamp=1,
                    smoke=.8*(1-smooth(t)),burnout=1-smooth(t),ribbon=-5+2*t,
                    face=1,squint=1.,gaze=.7,mouth=-.82,rev=1.,phase=t)
    if row=='donut':
        # A full sampled revolution; actual orbit and traction are engine-owned.
        return Pose(lift=-1.+1.4*math.sin(2*a),tilt=1.8*math.sin(a),
                    roll=720*t,rear_roll=1440*t,steer=26.,lamp=1.,smoke=.9,
                    burnout=1.,face=1,squint=.84,gaze=.45,mouth=-.6,
                    rev=.9,ribbon=-4.,phase=t)
    if row in ('recover','brake'):
        u=smooth(t); shock=math.sin(a*1.5)*(1-u)
        return Pose(lift=-1+u-2*shock,tilt=2.4*(1-u)+.9*shock,
                    roll=360*(1-(1-t)**2),lamp=1-.35*u,smoke=.33*(1-u),
                    ribbon=-3*(1-u),face=1,squint=-.65*(1-u)-.2*u,
                    mouth=.85*(1-u)+.35*u,gaze=-.3,rev=.15*(1-u),phase=t)
    if row=='hit':
        u=math.sin(math.pi*t);return Pose(lift=-2.8*u,tilt=3.6*u*math.cos(a),
                    lamp=.7,face=1,squint=-.9,blink=.82*u,gaze=-.5,
                    mouth=.85,ribbon=3*u,phase=t)
    if row=='death':
        u=smooth(t)
        collapse=track(t,[(0,0),(.20,.15),(.40,.85),(.58,.64),(.76,1),(1,1)])
        hood=track(t,[(0,.19),(.28,.22),(.46,1.12),(.65,.89),(.80,1),(1,1)])
        return Pose(lift=-2*collapse,tilt=1.5*collapse,flat=collapse,damage=.72+.28*u,
                    hood=hood,smoke=.5+.25*u,ribbon=-5*u,
                    face=1,squint=-.85,blink=smooth((t-.45)/.4),mouth=.65,phase=t)
    if row=='death_idle': return Pose(lift=-2,tilt=1.5,flat=1,damage=1,hood=1,
                    smoke=.65,ribbon=-5,face=1,blink=1.,mouth=.4,phase=t)
    if row=='boss_drive':
        # Flat out: the wheels a blur of spokes, the body hunched on its
        # springs, the throttle shaking it.
        shake=math.sin(4*a)
        return Pose(lift=.8*shake,tilt=-1.2+.4*math.sin(2*a),roll=720*t,rear_roll=900*t,
                    lamp=1.,smoke=.35,burnout=.35,ribbon=-5+.8*math.sin(2*a),
                    face=1,squint=.9,gaze=.75,mouth=-.7,rev=.75,phase=t)
    if row=='spring_coil':
        # The body settles onto the suspension before the jump. The two
        # compressions and the final crouch are the visible warning.
        compression=track(t,[(0,0),(.22,6),(.40,2),(.63,8),(.78,5),(1,9)])
        return Pose(lift=0.,tilt=-.12*compression,spring=-compression,
                    roll=720*t,rear_roll=720*t,lamp=1.,ribbon=2*math.sin(3*a),
                    face=1,squint=.7,gaze=.9,mouth=-.3+.9*smooth(t),rev=.4*smooth(t),phase=t)
    if row=='spring_jump':
        # The pop: the coils throw the chassis up off the wheels.
        u=smooth(min(1.,t*2.3))
        # Quick extension, slight overshoot, then rebound to the airborne pose.
        extension=track(t,[(0,-9),(.20,17),(.44,36),(.72,29),(1,33)])
        return Pose(lift=1.5*u,tilt=-1.08+3.28*u,spring=extension,lamp=1.,
                    roll=720+360*t,rear_roll=720+360*t,ribbon=-6*u,
                    face=1,squint=.4,gaze=.4,mouth=.9,rev=.6,phase=t)
    if row=='airborne':
        # Out of a portal: wheels hanging on their springs, still spinning,
        # the nose dipping into the fall. A grin.
        return Pose(lift=1.5*math.sin(a),tilt=1.6+1.2*math.sin(a),spring=34+3*math.sin(2*a),
                    roll=540*t,rear_roll=540*t,lamp=1.,ribbon=-6+1.5*math.sin(2*a),
                    face=1,squint=.2,gaze=.2,mouth=.75,phase=t)
    raise ValueError(row)


def _part(c,name,at,key,draw,angle=0.):
    with c.part(name,at=at,degrees=angle,key=(name,key)):
        if not c.cached: draw(c)


def _poly(c,v,pts,color,edge=INK,w=1.4): c.poly([v.project(p) for p in pts],color,edge,w)
def _line(c,v,pts,color,w=1.4): c.line([v.project(p) for p in pts],color,w)

def _ring(v,l,y,z,r,ry=None):
    ry=r if ry is None else ry
    return [v.project((l,y+ry*math.sin(math.tau*i/40),z+r*math.cos(math.tau*i/40))) for i in range(40)]


def _wheel(c,v,side,flat,hub=False,angle=0.):
    # The tire has a curved shoulder and a recessed rim. Use the same
    # center and contact radius for the tread, sidewall and rotating hub.
    r=RADIUS; ry=r*(1-.15*flat); outside=side*10.; inside=-outside
    ring=lambda l,r,ry: _ring(v,l,0.,0.,r,ry)
    def rr(l,r):return ring(l,r,r*(1-.15*flat))
    if not hub:
        c.poly(hull(rr(-7.3,r)+rr(7.3,r)+rr(-10.4,r-2.3)+rr(10.4,r-2.3)),BLACK,INK,1.5)
        front=1. if v.c>=0 else -1.
        def pt(l,rad,t):return (l,rad*(1-.15*flat)*math.sin(t),front*rad*math.cos(t))
        # Three tread bands meet the rounded shoulders, not a flat cylinder.
        bands=[(-10.4,r-2.3),(-7.3,r),(-3.1,r), (3.1,r),(7.3,r),(10.4,r-2.3)]
        for k in range(18):
            a=-math.pi/2+math.pi*k/18; b=-math.pi/2+math.pi*(k+1)/18
            shade=round(31+28*math.sin(math.pi*(k+.5)/18)**.8)
            for j,((l0,r0),(l1,r1)) in enumerate(zip(bands,bands[1:])):
                g=shade+(7 if j in (0,4) else 0)
                _poly(c,v,[pt(l0,r0,a),pt(l1,r1,a),pt(l1,r1,b),pt(l0,r0,b)],(g,g+2,g+7),None)
        for l in (-5.,0.,5.):
            _line(c,v,[pt(l,r,-math.pi/2+math.pi*i/36) for i in range(37)],'#23242a',.9)
        for k in range(1,12):
            a=-math.pi/2+math.pi*k/12
            for sign in (-1,1):
                _line(c,v,[pt(sign*1.1,r,a),pt(sign*5.,r,a+.06),pt(sign*9.,r-.8,a+.10)],'#23242a',.85)
        if v.depth((side,0,0))<0:
            c.poly(rr(inside,24.7),'#353740',INK,.8)
            c.poly(rr(inside+.2*(-side),18.6),'#292b32','#484952',.8)
            c.poly(rr(inside+.4*(-side),12.3),'#555961',INK,.9)
        else:
            c.poly(rr(outside,24.7),'#3c3e47',INK,1.)
            c.poly(rr(outside+.12*side,23.1),'#555661',None)
            c.poly(rr(outside+.24*side,22.2),'#303139',None)
            c.poly(rr(outside+.34*side,20.6),'#d3c9b8',INK,.8)
            c.poly(rr(outside+.45*side,19.5),WHITE,None)
            c.poly(rr(outside+.55*side,15.5),'#9a9388',None)
            c.poly(ring(outside+.65*side,14.6,14.6),STEEL,INK,1.)
            # A soft crescent along the upper shoulder gives the rubber volume.
            _line(c,v,[(outside+.15*side,-23.7*math.sin(math.pi*i/24)*(1-.15*flat),23.7*math.cos(math.pi*i/24)) for i in range(2,23)],'#777983',.85)
        return
    if v.depth((side,0,0))<-.0001:return
    # A dished chrome hubcap with five pressed spokes and a center cap.
    c.poly(ring(outside+side,13.7,13.7),'#9ca7ad',INK,.85)
    c.poly(ring(outside+1.15*side,12.5,12.5),'#e9eff0',None)
    c.poly(ring(outside+1.3*side,11.,11.),'#626c77',STEEL,.7)
    def polar(radius,a,offset):return (outside+offset*side,radius*math.sin(a),radius*math.cos(a))
    for k in range(5):
        a=math.radians(angle+k*72)
        _poly(c,v,[polar(4.5,a-.26,1.6),polar(10.9,a-.16,1.55),polar(10.9,a+.16,1.55),polar(4.5,a+.26,1.6)],CHROME,INK,.65)
        _line(c,v,[polar(5.4,a-.12,1.7),polar(10.3,a-.08,1.7)],WHITE,.85)
        _poly(c,v,[polar(6.5,a+.52,1.4),polar(8.1,a+.52,1.4),polar(8.1,a+.71,1.4),polar(6.5,a+.71,1.4)],BLACK,None)
    c.poly(ring(outside+1.85*side,5.2,5.2),CHROME,INK,.85)
    c.poly(ring(outside+2.1*side,3.6,3.6),'#75838b',STEEL,.7)
    c.poly(ring(outside+2.3*side,2.1,2.1),WHITE,None)


# Upper sill profiles, including raised rear fins and rounded hood.
TOP=[(-185,-18),(-182,-29),(-176,-40),(-167,-51),(-159,-46),
     (-146,-41),(-111,-39),(-81,-38),(-39,-38),(34,-38),
     (78,-39),(113,-40),(137,-39),(157,-36),(174,-31),(182,-27),(185,-24)]

def _top_at(z):
    for (a,y0),(b,y1) in zip(TOP,TOP[1:]):
        if z<=b:return y0+(y1-y0)*(z-a)/(b-a)
    return TOP[-1][1]


def _side_shape(side):
    l=side*64
    pts=[(l,y,z) for z,y in TOP]+[(l,10,185),(l,16,174)]
    for z0 in reversed(AXLES):
        # Open wheel arches on the lower contour, not black painted circles.
        pts.extend((l,12-44*math.sin(math.pi*i/24),z0+33*math.cos(math.pi*i/24)) for i in range(25))
    pts.extend([(l,16,-176),(l,9,-185)])
    return pts


def _chassis(c,v):
    near=-1 if v.s>=0 else 1; far=-near
    _bumper(c,v,-1 if v.c>=0 else 1)
    _poly(c,v,_side_shape(far),MID)
    # Top deck, cabin opening and curved fender shoulders are all real
    # surfaces connecting the two sides of the same vehicle.
    for a,b,col in [(-185,-86,RED),(-86,40,BLACK),(40,185,LIGHT)]:
        if a==-185 and v.c<0:continue
        ya,yb=_top_at(a),_top_at(b)
        _poly(c,v,[(far*64,ya,a),(far*64,yb,b),(near*64,yb,b),(near*64,ya,a)],col)
    for a,b in [(-185,-86),(40,185)]:
        za=[a]+[z for z,_ in TOP if a<z<b]+[b]
        for side in (-1,1):
            pts=[(side*64,_top_at(z),z) for z in za]+[(side*45,_top_at(z)-4,z) for z in reversed(za)]
            _poly(c,v,pts,LIGHT if side==near else MID,None)
    # The inner wheel wells are dark cavities, not the red far body panel.
    for z0 in AXLES:
        pts=[(near*63.8,12-44*math.sin(math.pi*i/24),z0+33*math.cos(math.pi*i/24))
             for i in range(25)]
        _poly(c,v,pts,BLACK,None)


def _rear_deck(c,v):
    # The trunk is closer than the cabin in a rear view. Its raised lip
    # hides the lower part of the rear seat; the outer fins are independent.
    _poly(c,v,[(-47,-39,-86),(47,-39,-86),(54,-34,-148),
               (55,-18,-185),(-55,-18,-185),(-54,-34,-148)],RED,INK,1.2)
    _line(c,v,[(-46,-39,-88),(46,-39,-88)],LIGHT,1.5)
    _line(c,v,[(-49,-21,-180),(49,-21,-180)],MID,1.2)


def _side_surface(side,y,z,damage=0.):
    # The middle of a door is convex. A dent reduces the depth and bends
    # the panel lines. The wheel openings and bumper mounts stay fixed.
    door=math.exp(-((z+14.)/61.)**4)
    roundness=3.1*door*math.sin(math.pi*max(0.,min(1.,(y+38.)/53.)))
    dent=damage*math.exp(-((z+27.)/24.)**2)*math.exp(-((y+18.)/19.)**2)
    return (side*(64.3+roundness-7.5*dent),y+5.8*dent,z+3.5*dent)


def _panel_color(t):
    # Color stops describe a curved enamel panel in one lighting environment.
    stops=((0.,(232,91,83)),(.12,(222,66,65)),(.28,(190,40,53)),
           (.51,(164,29,48)),(.71,(142,24,42)),(.89,(112,22,37)),(1.,(145,31,46)))
    for (a,c0),(b,c1) in zip(stops,stops[1:]):
        if t<=b:
            u=(t-a)/(b-a)
            return tuple(round(x+(y-x)*u) for x,y in zip(c0,c1))
    return stops[-1][1]


def _lower_profile():
    # Use the same sampled contour as the side shape, in increasing z order.
    return sorted([(z,y) for _,y,z in _side_shape(1)[len(TOP):]])


def _enamel(c,v,side,damage):
    # Each strip ends at the physical wheel arch or rocker. Do not paint
    # highlights into a wheel opening when the suspension extends.
    profile=_lower_profile()
    def point(z,bottom,t):
        return _side_surface(side,_top_at(z)+(bottom-_top_at(z))*t,z,damage)
    # Include the top-sill corners in the lower profile by interpolation.
    for z in sorted({z for z,_ in TOP} | set(range(-184,185,4))):
        if any(abs(z-p[0])<1e-7 for p in profile):continue
        for (a,ya),(b,yb) in zip(profile,profile[1:]):
            if a<z<b:
                profile.append((z,ya+(yb-ya)*(z-a)/(b-a)));profile.sort();break
    for k in range(24):
        a=k/24.;b=(k+1)/24.
        _poly(c,v,[point(z,y,a) for z,y in profile]+[point(z,y,b) for z,y in reversed(profile)],_panel_color((a+b)/2),None)


def _body_skin(c,v,damage=0.):
    near=-1 if v.s>=0 else 1
    # Rear/front fascias. Only the visible end is painted in front of the shell.
    end=185 if v.c>=0 else -185
    _poly(c,v,[(-64,_top_at(end),end),(64,_top_at(end),end),(64,10,end),(53,15,end),(-53,15,end),(-64,10,end)],RED)
    if end>0:
        _poly(c,v,[(-56,-10,end+.6),(56,-10,end+.6),(51,8,end),(-51,8,end)],BLACK,INK,1.)
        for l in range(-48,49,8): _line(c,v,[(l,-7,end),(l,6,end)],STEEL,2.)
    else:
        _poly(c,v,[(-49,-20,end-.8),(49,-20,end-.8),(49,-7,end-.8),(-49,-7,end-.8)],DARK,INK,1.)
        _line(c,v,[(-47,-18,end-1),(47,-18,end-1)],CHROME,2.)
        _poly(c,v,[(-17,-15,end-1.5),(17,-15,end-1.5),(17,-2,end-1.5),(-17,-2,end-1.5)],CHROME,INK,1.)
        _poly(c,v,[(-14,-12,end-2),(14,-12,end-2),(14,-5,end-2),(-14,-5,end-2)],CREAM,STEEL,.8)
        for l in (-9,-3,3,9): _line(c,v,[(l,-11,end-2.2),(l+1,-6,end-2.2)],INK,.9)
    # Visible side with a broad curved highlight and tapered side spear.
    def surface(pts):return [_side_surface(near,y,z,damage) for _,y,z in pts]
    def panel(pts,color,edge=INK,w=1.4):_poly(c,v,surface(pts),color,edge,w)
    def line(pts,color,w=1.4):_line(c,v,surface(pts),color,w)
    _poly(c,v,surface(_side_shape(near)),RED,INK,1.4)
    _enamel(c,v,near,damage)
    l=near*64.3
    # Reflections follow the curved sill and door rather than a flat stripe.
    line([(l,_top_at(z)+3,z) for z,_ in TOP],HI,1.15)
    panel([(l,-34,-68),(l,-33,-30),(l,-32,10),(l,-34,47),(l,-29,45),
           (l,-28,9),(l,-29,-30),(l,-31,-67)],'#e75b59',None)
    # The fender lips follow the actual arch contour.
    for z0 in AXLES:
        pts=[(l,12-44*math.sin(math.pi*i/24),z0+33*math.cos(math.pi*i/24))
             for i in range(25)]
        line(pts,DARK,2.7)
        line([(l,y-2,z) for l,y,z in pts[2:-2]],LIGHT,1.3)
    # Lower rocker chrome is split around the two arches.
    for a,b in [(-184,-140),(-70,77),(147,184)]:
        panel([(l,9,a),(l,9,b),(l,15,b),(l,15,a)],DARK,None)
        line([(l,9,a),(l,9,b)],STEEL,1.6)
    # The cream side spear follows the fenders above both wheel openings.
    # It must not bridge an empty arch when the springs extend.
    lower=[]
    for z in range(-139,176,2):
        y=-19.-4.*max(0.,1.-abs(z+28)/112.)
        for z0 in AXLES:
            d=(z-z0)/33.
            if abs(d)<1.:
                y=min(y,10.-44.*math.sqrt(1.-d*d))
        lower.append((l,y,z))
    upper=[(l,y-5.,z) for l,y,z in lower]
    panel(upper+lower[::-1],CREAM,STEEL,.8)
    line(upper,WHITE,.9)
    # Two-door body seam, handle, rear fin, fuel cap.
    line([(l,-37,-66),(l,-16,-68),(l,7,-64),(l,9,46),(l,-37,51)],DARK,1.5)
    line([(l,-31,-57),(l,-31,-39)],DARK,4.4)
    line([(l,-32,-56),(l,-32,-40)],STEEL,3.4)
    line([(l,-33,-55),(l,-33,-41)],WHITE,1.4)
    # A small key cylinder and a second reflection above the rocker.
    panel([(l,-31,-36),(l,-33,-34),(l,-31,-32),(l,-29,-34)],CHROME,INK,.65)
    line([(l,4,-64),(l,6,-30),(l,6,18),(l,4,48)],'#d4474a',1.1)
    if abs(v.s)>.25:
        panel([(l,-28,-151),(l,-31,-145),(l,-29,-137),(l,-24,-139),(l,-23,-148)],MID,INK,.7)
        line([(l,-28,-151),(l,-31,-145),(l,-29,-138)],HI,.8)
    panel([(l,-42,-168),(l,-32,-174),(l,-20,-182),(l,-23,-172)],'#ff6860',DARK,1.)
    line([(l,-41,-168),(l,-24,-178)],WHITE,1.)
    _bumper(c,v,1 if v.c>=0 else -1)
    # Wrap the bumper ends onto the visible side at both corners.
    if abs(v.s)>.12:
        for end in (-1,1):
            _poly(c,v,[(near*68,1,end*187),(near*66,2,end*174),
                       (near*66,8,end*174),(near*68,9,end*187)],CHROME,INK,1.)
            _line(c,v,[(near*68,2,end*186),(near*66,3,end*175)],WHITE,1.)
    # Hood seam and subtle fins on the deck.
    # At eye level the hood is read by its rounded shoulder, not by lines
    # painted across a nearly edge-on horizontal surface.
    for side in (-1,1):
        if v.depth((side,0,0))>=0:
            _line(c,v,[(side*58,_top_at(z)+1,z) for z in (48,78,113,137,157,174)],HI,1.1)


def _bumper(c,v,end):
    # The far bumper is behind the body. Round the ends around the corners.
    z=end*187
    outline=[(-68,1,z),(-65,0,z+end*3),(65,0,z+end*3),(68,1,z),
             (68,8,z),(58,11,z),(-58,11,z),(-68,8,z)]
    _poly(c,v,outline,STEEL,INK,1.4)
    _poly(c,v,[(-67,1,z),(67,1,z),(63,6,z),(-63,6,z)],CHROME,None)
    _line(c,v,[(-64,2,z+end),(64,2,z+end)],WHITE,1.5)
    for l0 in (-36,36):
        _line(c,v,[(l0,-3,z+end*2),(l0,13,z+end*2)],STEEL,4.8)
        _line(c,v,[(l0,-2,z+end*3),(l0,11,z+end*3)],CHROME,2.8)



def _bench(c,v,z):
    near=-1 if v.s>=0 else 1
    # Rounded upholstered cushion with a separate padded back and piping.
    cushion=[(-43,-34,z-19),(43,-34,z-19),(46,-34,z+6),(43,-36,z+20),
             (34,-39,z+22),(-34,-39,z+22),(-43,-36,z+20),(-46,-34,z+6)]
    back=[(-43,-32,z-16),(43,-32,z-16),(44,-47,z-20),(42,-57,z-23),
          (36,-64,z-24),(26,-66,z-24),(-26,-66,z-24),(-36,-64,z-24),
          (-42,-57,z-23),(-44,-47,z-20)]
    rear=[(l*.97,y+1,p-9) for l,y,p in back]
    def base():
        _poly(c,v,[(l,y+6,p) for l,y,p in cushion],LEATHER,INK,1.1)
        _poly(c,v,cushion,CREAM,INK,1.1)
        _line(c,v,[(-37,-36,z+18),(-26,-38,z+21),(26,-38,z+21),(37,-36,z+18)],WHITE,1.5)
    def padded_back():
        _poly(c,v,back if v.c<0 else rear,'#a57954',INK,1.2)
        # The rounded side joins both surfaces at the same physical contour.
        edge=[p for p in back if p[0]*near>25]
        outer=[(l*.97,y+1,p-9) for l,y,p in edge]
        _poly(c,v,edge+outer[::-1],'#c49a6f',INK,.9)
        if v.c>=0:
            _poly(c,v,back,CREAM,INK,1.2)
            _poly(c,v,[(-35,-38,z-17),(35,-38,z-17),(36,-53,z-21),(31,-61,z-23),
                        (-31,-61,z-23),(-36,-53,z-21)],'#d5b68a',None)
            for l in (-28,-14,0,14,28):
                _line(c,v,[(l,-37,z-17),(l,-49,z-20),(l,-60,z-23)],'#9c7553',1.05)
                _line(c,v,[(l-2,-38,z-17),(l-2,-50,z-21),(l-2,-59,z-23)],'#f7e1b9',1.2)
            _line(c,v,[(-40,-53,z-22),(-35,-62,z-24),(-26,-64,z-24),(26,-64,z-24),
                       (35,-62,z-24),(40,-53,z-22)],WHITE,1.4)
        else:
            _poly(c,v,rear,'#a97f5d',INK,1.2)
            _poly(c,v,[(-32,-39,z-29),(32,-39,z-29),(34,-53,z-31),(27,-60,z-33),
                        (-27,-60,z-33),(-34,-53,z-31)],'#ba9068',None)
            _line(c,v,[(-36,-37,z-27),(-37,-53,z-31),(-29,-61,z-33),
                       (29,-61,z-33),(37,-53,z-31),(36,-37,z-27)],CREAM,1.3)
    if v.c>=0:padded_back();base()
    else:base();padded_back()


def _soft_top(c,v):
    _poly(c,v,[(-43,-39,-84),(43,-39,-84),(40,-47,-75),(-40,-47,-75)],DARK)
    _line(c,v,[(-40,-43,-81),(40,-43,-81)],LEATHER,1.3)


def _dashboard(c,v):
    _poly(c,v,[(-55,-37,41),(55,-37,41),(49,-47,32),(-49,-47,32)],DARK,INK,1.3)
    _poly(c,v,[(-49,-47,32),(49,-47,32),(47,-34,29),(-47,-34,29)],'#713238',INK,1.1)
    _line(c,v,[(-48,-46,31),(48,-46,31)],CHROME,1.4)
    # The gauges face the cabin. Do not draw them through the hood.
    if v.c<.1:
        for l,r in ((17,4.8),(29,3.4),(6,3.4)):
            pts=[(l+r*math.cos(math.tau*i/28),-41+r*math.sin(math.tau*i/28),28.5) for i in range(28)]
            _poly(c,v,pts,BLACK,CHROME,.9)
            _line(c,v,[(l,-41,28),(l+r*.53,-43,28)],CREAM,.85)
        for l in (-29,-19,-9):
            _line(c,v,[(l,-41,28),(l+5,-41,28)],CHROME,1.)
    # Steering column and three-spoke wheel on the physical driver's side.
    _line(c,v,[(24,-42,30),(24,-49,18)],INK,4.5)
    _line(c,v,[(24,-42,30),(24,-49,18)],STEEL,2.3)
    def p(a,r):return (24+r*math.cos(a),-49+r*.82*math.sin(a),18+r*.45*math.sin(a))
    pts=[p(math.tau*i/40,12.) for i in range(41)]
    _line(c,v,pts,INK,3.7)
    _line(c,v,pts,'#e5ceb0',2.1)
    for a in (math.pi*.5,math.pi*1.17,math.pi*1.83):_line(c,v,[(24,-49,18),p(a,10.)],CHROME,1.9)
    c.oval(v.project((24,-49,18)),2.1,2.6,STEEL,INK,.7)


def _windshield(c,v):
    base=[(-55,-39,42),(55,-39,42)]
    top=[(-46,-81,24),(46,-81,24)]
    _poly(c,v,[base[0],base[1],top[1],top[0]],GLASS_DARK,INK,2.)
    _poly(c,v,[(-50,-42,41),(50,-42,41),(43,-77,25),(-43,-77,25)],GLASS,CHROME,1.7)
    _poly(c,v,[(-48,-45,39),(48,-45,39),(45,-57,35),(-45,-57,35)],'#6c9caa',None)
    _poly(c,v,[(-34,-45,39),(-23,-45,39),(-1,-75,26),(-10,-75,26)],'#c0e1e1',None)
    _line(c,v,[(-30,-45,39),(-7,-76,26)],WHITE,1.25)
    _line(c,v,[(14,-45,39),(35,-74,27)],'#a8d3d8',1.4)
    _line(c,v,[(0,-40,42),(0,-80,24)],STEEL,1.5)
    _line(c,v,[base[0],top[0],top[1],base[1]],CHROME,2.6)


def _cockpit(c,v):
    # Reverse the longitudinal paint order in rear views. The rear seat and
    # folded top then cover the parts of the windshield in front of them.
    components=[_soft_top,lambda c,v:_bench(c,v,-52.),
                lambda c,v:_bench(c,v,13.),_dashboard,_windshield]
    if v.c<0: components.reverse()
    for draw in components: draw(c,v)


def _gift(c,v,bow=False,ribbon=0.):
    z=88.
    if not bow:
        _poly(c,v,[(-64,-36,z-5),(64,-36,z-5),(64,-36,z+6),(-64,-36,z+6)],GOLD, GOLD_DARK,.8)
        for side in (-1,1):
            if v.depth((side,0,0))>=0:
                # Keep band above the wheel arch at this longitudinal position.
                _poly(c,v,[(side*64.8,-36,z-5),(side*64.8,-36,z+6),(side*64.8,-14,z+6),(side*64.8,-14,z-5)],GOLD,GOLD_DARK,.8)
        return

    knot=(0,-44,z)
    knot2=v.project(knot)

    def ribbon_strip(sign, front=True):
        dz = 28 if front else 17
        lift = ribbon if front else ribbon * 0.55
        y0 = -40 if front else -43
        pts=[
            knot,
            (sign*7,y0,z+8),
            (sign*15,y0-1,z+18),
            (sign*22,y0-2,z+dz+lift),
            (sign*18,y0-1,z+dz-5+lift),
            (sign*11,y0+1,z+dz+4+lift),
            (sign*5,y0+2,z+18),
        ]
        _poly(c,v,pts,GOLD,GOLD_DARK,1.)
        # Slight fork at the tail end helps it read as ribbon instead of a rod.
        _line(c,v,[(sign*16,y0,z+dz-1+lift),(sign*21,y0-2,z+dz+lift)],GOLD_HI,1.0)
        _line(c,v,[(sign*12,y0+2,z+dz+2+lift),(sign*17,y0+1,z+dz-3+lift)],GOLD_HI,.9)

    # Put the far tail first so the knot and near tail sit above it.
    ribbon_strip(-1, front=False)
    ribbon_strip(1, front=True)

    for sign in (-1,1):
        # More sculpted loops: taller outer crest, pinched inner throat.
        outer=[
            knot,
            (sign*8,-49,z+sign*4),
            (sign*20,-58,z+sign*8),
            (sign*32,-61,z+sign*15),
            (sign*42,-57,z+sign*24),
            (sign*45,-49,z+sign*31),
            (sign*39,-41,z+sign*31),
            (sign*27,-38,z+sign*23),
            (sign*15,-39,z+sign*14),
            (sign*6,-42,z+sign*7),
        ]
        inner=[
            (sign*8,-45,z+sign*9),
            (sign*16,-51,z+sign*12),
            (sign*25,-53,z+sign*17),
            (sign*30,-49,z+sign*21),
            (sign*26,-43,z+sign*21),
            (sign*18,-42,z+sign*16),
            (sign*10,-43,z+sign*11),
        ]
        _poly(c,v,outer,GOLD,GOLD_DARK,1.2)
        _poly(c,v,inner,'#9e6d16',None)
        # Lit upper ribbon edge and underside fold.
        _line(c,v,[outer[i] for i in (0,1,2,3,4)],GOLD_HI,1.4)
        _line(c,v,[outer[i] for i in (6,7,8,9,0)],'#cc952d',1.0)
        fold=[
            (sign*6,-46,z+sign*1),
            (sign*18,-56,z+sign*5),
            (sign*28,-58,z+sign*11),
            (sign*29,-55,z+sign*13),
            (sign*17,-51,z+sign*7),
        ]
        _poly(c,v,fold,'#f1c55a',None)

    # Narrow vertical wrap that visibly ties the hood band to the bow.
    _poly(c,v,[(-6,-49,z-4),(6,-49,z+4),(7,-39,z+4),(-7,-39,z-4)],GOLD,GOLD_DARK,1.)
    _poly(c,v,[(-3.5,-48,z-1),(3.5,-48,z+1),(4,-40,z+1),(-4,-40,z-1)],'#f0cb67',None)
    c.oval(knot2,6.5,5.4,GOLD,GOLD_DARK,1.1)
    c.oval((knot2[0]-1.8,knot2[1]-1.6),3.2,1.6,GOLD_HI,None)
    c.oval((knot2[0]+1.6,knot2[1]+1.1),2.1,1.4,'#b67a1e',None)


def _lamp(c,v,side,charge,dead):
    # Headlamps on the front corners, with a visible thickness from profile.
    l=side*49; y=-22; z=182
    pts=[v.project((l+10*math.cos(math.tau*i/36),y+10*math.sin(math.tau*i/36),z+2)) for i in range(36)]
    c.poly(hull(pts+[v.project((l,y-10,z-6)),v.project((l,y+10,z-6))]),STEEL,INK,1.)
    if v.c>0:
        c.poly(pts,CHROME,INK,.8)
        c.poly([v.project((l+7.5*math.cos(math.tau*i/36),y+7.5*math.sin(math.tau*i/36),z+3)) for i in range(36)],
               '#635c59' if dead else '#fffbe0' if charge>.35 else '#ead6ac',STEEL,.7)
    if dead:return
    if charge>.35:
        q=v.project((l,y,z+3));c.line([(q[0]-5,q[1]),(q[0]+5,q[1])],'#fff7ce',1.3)



def _boss_eye(c,v,side,q):
    """Articulate the headlight lens about its fixed fender mount.

    The near lens faces outwards. In a front-quarter view, turn the far
    lens towards the visible side to keep both eyes readable. Reduce this
    turn to zero as the front passes out of view. The metal shutters and
    pupil follow the same lens plane.
    """
    wrap=38.
    if side*v.s>0.:
        # Keep the normal outward in the front view and rear views.
        turn=smooth(abs(v.s))*smooth(v.c/.30)
        wrap=38.-60.*turn
    ang=math.radians(wrap*q.face)
    normal=(side*math.sin(ang),0.,math.cos(ang))
    if v.depth(normal)<=.015: return
    # Avoid seeing the far corner through the hood during rear-quarter turns.
    if v.c < -.04 and v.depth(normal)<.45:return
    tangent=(math.cos(ang),0.,-side*math.sin(ang))
    l,y,z=side*50.,-23.,181.5
    def p(u,w,offset=0.):
        return (l+u*tangent[0]+offset*normal[0],y+w,z+u*tangent[2]+offset*normal[2])
    def poly(pts,col,edge=INK,width=1.):
        _poly(c,v,[p(u,w,o) for u,w,o in pts],col,edge,width)
    def oval(cx,cy,rx,ry,col,edge=INK,width=1.,offset=1.5):
        poly([(cx+rx*math.cos(math.tau*i/40),cy+ry*math.sin(math.tau*i/40),offset)
              for i in range(40)],col,edge,width)
    # The bulb gradually acquires a pupil during the notice, and the housing
    # grows only slightly; no extra pair of eyes or windshield face.
    f=q.face;rx=10.+5.2*f;ry=10.+5.8*f
    oval(0,0,rx+1.6,ry+1.5,STEEL,INK,1.25,0.)
    oval(0,0,rx,ry,CHROME,INK,.85,.8)
    failed=q.damage>=(.92 if side<0 else .98)
    oval(0,0,rx-2.,ry-2.,'#645b5c' if failed else '#f8e9c9',STEEL,.75,1.3)
    if failed:
        _line(c,v,[p(-5,-4,2),p(0,0,2),p(4,6,2)],INK,1.2)
        return
    # Local gaze points ahead, away, or back across the arena; both eyes
    # maintain their fixed mount and visibility through yaw.
    r=(6.8-1.9*max(0.,-q.squint))*f
    if r>.15:
        # Focus along the vehicle's forward axis, through the corner lens.
        gaze=-side*q.gaze*2.0
        oval(gaze,.7,r,r*1.12,'#7a9aa2',INK,1.05,1.8)
        oval(gaze+.22,.7,r*.60,r*.76,BLACK,None,0.,2.1)
        oval(gaze-1.1,-.9,max(.3,r*.22),max(.3,r*.22),WHITE,None,0.,2.2)
    # Metal shutters are clipped to the circular lens. Angry brows slope down
    # toward the nose; worried brows rise there. Blink closes from both ends.
    ex=rx-1.5; ey=ry-1.5
    # Define a slanted cut across the pupil and sample circular boundary.
    def shutter(upper):
        pts=[];pts2=[]
        for i in range(41):
            u=-ex+2*ex*i/40; cap=ey*math.sqrt(max(0.,1-(u/ex)**2))
            if upper:
                cut=-ey*.70+f*(q.blink*ey*.96+max(0.,q.squint)*ey*.52)
                cut+=-side*u*q.squint*.54*f
                inner=max(-cap,min(cap,cut))
                pts.append((u,-cap,2.6));pts2.append((u,inner,2.6))
            else:
                cut=ey*.78-f*(q.blink*ey*.95+max(0.,-q.squint)*ey*.13)
                inner=max(-cap,min(cap,cut))
                pts.append((u,cap,2.6));pts2.append((u,inner,2.6))
        poly(pts+list(reversed(pts2)),RED if upper else DARK,None)
        _line(c,v,[p(u,w,2.8) for u,w,_ in pts2],INK,1.65 if upper else 1.0)
    shutter(True)
    shutter(False)
    if q.damage>.30 and side<0:
        _line(c,v,[p(-6,-8,3.),p(-2,-3,3.),p(1,-4,3.),p(3,5,3.),p(7,8,3.)],DARK,1.15)
        _line(c,v,[p(-2,-3,3.),p(-6,2,3.),p(-8,6,3.)],STEEL,.9)
    if q.damage>.6 and side<0:
        # Missing glass at the lower corner exposes the dark reflector.
        poly([(5,7,3.1),(9,4,3.1),(13,7,3.1),(9,11,3.1),(4,12,3.1)],'#403c42',STEEL,.85)
        _line(c,v,[p(5,7,3.2),p(9,4,3.2),p(13,7,3.2)],WHITE,.95)
    if q.damage>.6 and side>0:
        _line(c,v,[p(-7,4,3.),p(-1,1,3.),p(5,-7,3.)],DARK,1.3)


def _grille_expression(c,v,q):
    # A flexible dark grille insert between the unchanged chrome bumper and
    # hood. Subtle mouth shapes, not teeth or an extra face on the windshield.
    if v.c<=.08 or q.face<=.02:return
    z=186.7
    half=48.; opening=3.8+5.2*max(0.,q.mouth)
    curve=4.2*q.mouth
    def center(x): return -3.+curve*(1.-(x/half)**2)
    up=[(x,center(x)-opening*math.sqrt(max(0.,1.-(x/half)**2)),z) for x in range(-48,49,4)]
    down=[(x,center(x)+opening*math.sqrt(max(0.,1.-(x/half)**2)),z) for x in range(48,-49,-4)]
    _poly(c,v,[(-55,-10,z),(55,-10,z),(52,8,z),(-52,8,z)],DARK,None)
    _poly(c,v,up+down,BLACK,STEEL,1.2)
    for x in range(-40,41,10):
        h=opening*math.sqrt(max(0.,1.-(x/half)**2))*.78
        _line(c,v,[(x,center(x)-h,z+.3),(x,center(x)+h,z+.3)],STEEL,1.4)
    _line(c,v,up,CHROME,1.1)
    _line(c,v,down,CHROME,1.1)


def _spring(c,mount):
    # Draw a coil-over between the hub and the chassis. The mounts move
    # with their own endpoints, not with a yellow energy ring.
    hub=(0.,-7.); dx=mount[0]-hub[0];dy=mount[1]-hub[1]
    length=math.hypot(dx,dy)
    if dy>=-12. or length<12.:return
    nx,ny=-dy/length,dx/length
    def point(u,w=0.):
        return (hub[0]+dx*u+nx*w,hub[1]+dy*u+ny*w)
    # The lower control arm and steering knuckle remain attached at both ends.
    # Paint behind the piston. Their depth is already set by the wheel track.
    if length>36.:
        pivot=point(.91,-9.)
        joint=point(.07,-4.)
        c.line([pivot,joint,point(.13,2.)],INK,5.4)
        c.line([pivot,joint,point(.13,2.)],STEEL,3.0)
        c.oval(pivot,2.7,2.7,CHROME,INK,.8)
    # Piston rod, lower cylinder and upper/lower spring seats.
    c.line([hub,mount],INK,8.)
    c.line([hub,mount],CHROME,4.3)
    c.line([point(.06),point(.49)],STEEL,7.)
    c.line([point(.08,-1.7),point(.47,-1.7)],CHROME,1.4)
    for u in (.18,.87):
        c.line([point(u,-8.5),point(u,8.5)],INK,4.6)
        c.line([point(u,-7.5),point(u,7.5)],STEEL,2.8)
    # The back half of each turn is darker. The front half has a narrow
    # metal highlight and retains the same number of turns as it extends.
    turns=6
    def helix(i):
        a=math.tau*i/24
        u=.19+.67*i/(turns*24)
        return point(u+.028*math.sin(a),7.0*math.cos(a))
    pts=[helix(i) for i in range(turns*24+1)]
    for front in (False,True):
        for k in range(turns):
            start=k*24+(12 if front else 0)
            seg=pts[start:start+13]
            c.line(seg,INK,4.5)
            c.line(seg,CHROME if front else STEEL,2.8)
            if front:
                c.line(seg[1:-1],WHITE,.85)
    for p in (hub,mount):
        c.oval(p,4.9,3.2,STEEL,INK,1.)
        c.oval(p,1.8,1.6,CHROME,INK,.6)


TIRE_SMOKE_PALETTE=((93,99,109),(151,160,169),(202,210,213),(242,244,239))


def _tire_smoke(c,v,q,side):
    # The shared density renderer joins the expanding lobes. Birth and
    # fade are continuous at the loop boundary. Use a small local canvas.
    origin=(88.,99.)
    lobes=[]
    for i in range(12):
        u=(2*q.phase+i/12+(0.19 if side>0 else 0.))%1.
        weight=smooth(u/.10)*(1-smooth((u-.76)/.24))
        x,y=v.project((side*(3+10*u),0.,-(5+53*u)))
        curl=math.sin(math.tau*(u*1.1+i*.37))
        x+=curl*(2+3*u)
        y=-4-20*u-36*u*u+curl*(3+4*u)
        r=6.5+18*u
        lobes.append(Billow((origin[0]+x,origin[1]+y),r*(1.12+.25*abs(v.s)),r*.82,weight*(.87+.13*math.cos(i*2.4))))
    fx=Effect((176,110),c.s)
    fx.cloud(lobes,TIRE_SMOKE_PALETTE,phase=math.tau*2*q.phase,detail=2.0,
             opacity=.94*q.smoke,threshold=.11,softness=.15,ground=origin[1]+1.)
    # Composite the local effect at the part pivot, at the same sample scale.
    c.local.image.alpha_composite(fx.image,tuple(round((p-o)*c.s) for p,o in zip(c.center,origin)))


def _tail_lamp(c,v,side):
    if v.c>=.08:return
    l=side*53.;z=-187.
    _poly(c,v,[(l-7,-31,z),(l+7,-31,z),(l+6,-14,z),(l-6,-14,z)],CHROME,INK,1.)
    _poly(c,v,[(l-5,-28,z-1),(l+5,-28,z-1),(l+4,-17,z-1),(l-4,-17,z-1)],'#ed4b43',DARK,.8)
    _line(c,v,[(l-3,-27,z-2),(l-3,-19,z-2)],HI,1.)


def _damage(c,v,amount,hood):
    near=-1 if v.s>=0 else 1;l=near*65
    def panel(pts,color,edge=None,w=1.):
        _poly(c,v,[_side_surface(near,y,z,amount) for _,y,z in pts],color,edge,w)
    def line(pts,color,w=1.):
        _line(c,v,[_side_surface(near,y,z,amount) for _,y,z in pts],color,w)
    if amount>.15 and abs(v.s)>.13:
        # The dent shares the deformation of the door and its side spear.
        # Dark inner folds and bright exposed metal describe the impact.
        size=.40+.60*amount
        def dent(pts):return [(l,-17+(y+17)*size,-27+(z+27)*size) for y,z in pts]
        panel(dent([(-30,-52),(-34,-38),(-27,-20),(-12,-7),(-4,-24),(-9,-47)]),'#792034')
        panel(dent([(-28,-49),(-27,-35),(-20,-21),(-11,-12),(-14,-36)]),'#a62e3f')
        panel(dent([(-30,-51),(-34,-38),(-28,-23),(-25,-40)]),'#ef6b60')
        line(dent([(-28,-48),(-23,-38),(-17,-30),(-12,-14)]),'#4b1c29',2.0)
        line(dent([(-12,-42),(-15,-31),(-10,-21)]),HI,1.2)
        # Scraped fender above the arch, never across the empty wheel well.
        for z in (123,130,138):
            line([(l,-35,z),(l,-33,z+6),(l,-35,z+10)],'#c2b9ab',1.1)
    if .15<amount<=.6:
        # One crack in the windshield: the dent is on the side, and the car is
        # hurt also from the front and from the rear.
        _line(c,v,[(9,-42,41),(0,-57,34),(20,-66,30)],WHITE,1.2)
    if amount>.6:
        if abs(v.s)>.13:
            panel([(l,-29,-65),(l,-24,-72),(l,-13,-61),(l,-8,-53),(l,-18,-58)],'#4e202c')
            line([(l,-29,-65),(l,-24,-72),(l,-13,-61),(l,-8,-53)],'#ef6c62',1.3)
            # Buckled rocker. Keep the original bumper geometry intact.
            line([(l,9,-64),(l,5,-40),(l,10,-23),(l,9,4)],STEEL,2.6)
            line([(l,8,-63),(l,4,-40),(l,9,-23),(l,8,4)],CHROME,.9)
        # Cracks remain within the windshield frame.
        for pts in [[(-26,-74,26),(-12,-60,33),(0,-57,34),(9,-42,41)],
                    [(-12,-60,33),(-25,-49,38)],[(0,-57,34),(20,-66,30)]]:
            _line(c,v,pts,WHITE,1.2)
    if hood>.02:
        # A small hood gap exposes a dark engine bay. The engine becomes
        # visible only as the hood opens further during the breakdown.
        _poly(c,v,[(-43,-39,50),(43,-39,50),(42,-36,168),(-42,-36,168)],BLACK)
        if hood<.35:return
        height=min(1.,(hood-.35)/.65)
        top=-40-9*height
        _poly(c,v,[(-25,-39,73),(25,-39,73),(25,top,73),(-25,top,73)],STEEL,INK,1.1)
        _poly(c,v,[(-25,top,73),(25,top,73),(25,top,123),(-25,top,123)],CHROME,INK,1.)
        for side in (-1,1):
            l=side*21
            _poly(c,v,[(l-8,top,81),(l+8,top,81),(l+8,top-3*height,113),(l-8,top-3*height,113)],STEEL,INK,1.)
            for z in range(84,115,7):_line(c,v,[(l-6,top-1,z),(l+6,top-1,z)],CHROME,.9)
        _line(c,v,[(0,top,116),(0,top+4,132),(0,-39,153)],BLACK,4.)
        _line(c,v,[(0,top,116),(0,top+4,132),(0,-39,153)],STEEL,1.2)
        _poly(c,v,[(-34,-40,152),(34,-40,152),(34,-36,163),(-34,-36,163)],STEEL,INK,1.)


def _raised_hood(c,v,angle):
    a=math.radians(17*angle)
    def point(l,z):return (l,-40-(z-45)*math.sin(a),45+(z-45)*math.cos(a))
    outline=[point(-45,45),point(45,45),point(42,160),point(32,174),point(-32,174),point(-42,160)]
    _poly(c,v,[(l,y+2.8,z) for l,y,z in outline],DARK,INK,1.3)
    _poly(c,v,outline,RED,INK,1.6)
    _line(c,v,[point(0,49),point(0,169)],HI,1.6)
    _line(c,v,[point(-41,55),point(-38,154)],LIGHT,2.)


def view_frame(q:Pose,yaw:float,*,gift=True):
    c=PartScene(sys.modules[__name__],subpixel=True); v=View('car',yaw,'Car',pitch=CAMERA_PITCH)
    # Nose-up suspension pitch follows the physical forward axis in either facing.
    q=replace(q,tilt=q.tilt*v.s/math.sin(math.radians(BOSS_YAW)))
    near=-1 if v.s>=0 else 1; far=-near
    max_depth=max(v.depth((s*HALF_TRACK,0,z)) for s in (-1,1) for z in AXLES)
    base=(210.,GROUND-RADIUS-max_depth*v.sp)
    # Tire contact is fixed; the body pitches independently around the axle
    # plane. No world translation is baked into the attack artwork.
    body=(base[0]+1.6*q.rev*v.s*math.sin(math.tau*(4*q.phase+5*q.phase*q.phase)),base[1]-q.lift+2*q.flat-q.spring)
    key=round(yaw,4)
    def wheel(side,z,end):
        dx,dy=v.project((side*HALF_TRACK,0,z));at=(base[0]+dx,base[1]+dy+RADIUS*.15*q.flat)
        name=end+('_left' if side>0 else '_right')
        wheel_v=View('wheel',yaw+(q.steer if end=='front' else 0.),'Wheel',pitch=CAMERA_PITCH)
        roll=q.rear_roll if end=='rear' and q.rear_roll is not None else q.roll
        wk=(key,round(q.steer if end=='front' else 0.,2),round(q.flat,2))
        _part(c,name+'_tire',at,wk,lambda a:_wheel(a,wheel_v,side,q.flat))
        if wheel_v.depth((side,0,0))>=-.0001:
            # Roll is drawn on the physically projected hub plane, rather
            # than rotating the elliptical side view about the screen axis.
            _part(c,name+'_hub',at,(*wk,round(roll%72,2)),lambda a:_wheel(a,wheel_v,side,q.flat,True,roll))
    def draw_springs(side):
        if q.spring<1.:return
        for z,end in zip(AXLES,('rear','front')):
            dx,dy=v.project((side*HALF_TRACK,0,z))
            hub=(base[0]+dx,base[1]+dy+RADIUS*.15*q.flat)
            mx,my=v.project((side*HALF_TRACK,-31.,z))
            r=math.radians(q.tilt)
            mount=(body[0]+mx*math.cos(r)-my*math.sin(r)-hub[0],
                   body[1]+mx*math.sin(r)+my*math.cos(r)-hub[1])
            mount=tuple(round(x,2) for x in mount)
            _part(c,'spring_'+end+('_left' if side>0 else '_right'),hub,
                  (key,mount),lambda a,m=mount:_spring(a,m))
    def draw_smoke(side):
        if q.smoke<=.04 or (q.burnout<=.02 and q.damage>=.6):return
        dx,dy=v.project((side*HALF_TRACK,0.,AXLES[0]))
        at=(base[0]+dx,GROUND-1.)
        name='tire_smoke' if side==near else 'tire_smoke_far'
        _part(c,name,at,(key,side,round(q.phase,4),round(q.smoke,3)),
              lambda a:_tire_smoke(a,v,q,side))
    def draw_wheels(side):
        draw_springs(side)
        for z,end in sorted(zip(AXLES,('rear','front')),key=lambda x:v.depth((side*HALF_TRACK,0,x[0]))):
            wheel(side,z,end)
    draw_smoke(far)
    # Seen from the front, the rear tire smoke is behind the front axle.
    smoke_behind=v.c>.72
    if smoke_behind:draw_smoke(near)
    end_on=abs(v.s)<.2
    if end_on:
        for side in (far,near):draw_springs(side)
        for side,z,end in sorted(((s,z,e) for s in (-1,1) for z,e in zip(AXLES,('rear','front'))),
                                 key=lambda x:v.depth((x[0]*HALF_TRACK,0,x[1]))):
            wheel(side,z,end)
    else:
        draw_wheels(far)
    _part(c,'chassis',body,key,lambda a:_chassis(a,v),q.tilt)
    if not end_on:draw_wheels(near)
    # The body skin covers the tops of wheels and spring mounts. The
    # open arches expose the tires without allowing them through the paint.
    if gift and q.damage<.3 and v.c<0:
        _part(c,'bow',body,(key,round(q.ribbon,1)),lambda a:_gift(a,v,True,q.ribbon),q.tilt)
    _part(c,'cockpit',body,key,lambda a:_cockpit(a,v),q.tilt)
    if v.c<0:
        _part(c,'rear_deck',body,key,lambda a:_rear_deck(a,v),q.tilt)
    _part(c,'body_skin',body,(key,round(q.damage,2)),lambda a:_body_skin(a,v,q.damage),q.tilt)
    if q.damage>.01:
        _part(c,'damage',body,(key,round(q.damage,2),q.hood>.02),lambda a:_damage(a,v,q.damage,q.hood),q.tilt)
    if q.hood>.02:
        _part(c,'hood',body,(key,round(q.hood,2)),lambda a:_raised_hood(a,v,q.hood),q.tilt)
    if gift and q.damage<.3:
        _part(c,'ribbon',body,key,lambda a:_gift(a,v),q.tilt)
        if v.c>=0:
            _part(c,'bow',body,(key,round(q.ribbon,1)),lambda a:_gift(a,v,True,q.ribbon),q.tilt)
    if q.face>.02 and v.c>.08:
        _part(c,'grille_expression',body,(key,round(q.face,2),round(q.mouth,2)),lambda a:_grille_expression(a,v,q),q.tilt)
    for side,label in ((far,'far'),(near,'near')):
        name='left' if side>0 else 'right'
        if q.face>.02:
            eye_key=(key,round(q.face,2),round(q.squint,2),round(q.blink,2),round(q.gaze,2),round(q.damage,2))
            _part(c,'lamp_'+name,body,eye_key,lambda a:_boss_eye(a,v,side,q),q.tilt)
        elif v.c>.0001 or (side==near and v.c>-.05):
            _part(c,'lamp_'+name,body,(key,q.lamp>.35,q.damage>.45),lambda a:_lamp(a,v,side,q.lamp,q.damage>.45),q.tilt)
        if v.c<.08:
            _part(c,'tail_'+name,body,key,lambda a:_tail_lamp(a,v,side),q.tilt)
    if not smoke_behind:draw_smoke(near)
    if q.damage>.6 and q.smoke>.04:
        # Steam is a separate, chassis-mounted effect, never a hidden hitbox.
        pos=v.project((near*44,-38,113))
        r=math.radians(q.tilt);dx=pos[0]*math.cos(r)-pos[1]*math.sin(r);dy=pos[0]*math.sin(r)+pos[1]*math.cos(r)
        at=(body[0]+dx,body[1]+dy)
        def steam(a):
            origin=(37.,64.)
            lobes=[]
            for j in range(9):
                u=(q.phase+j/9.)%1.
                weight=smooth(u/.10)*(1-smooth((u-.65)/.35))
                x=math.sin(math.tau*(u*.72+j*.22))*(2+5*u)-8*v.s*u
                y=-3-39*u
                rad=3.5+9*u
                lobes.append(Billow((origin[0]+x,origin[1]+y),rad,rad*.83,weight))
            fx=Effect((74,70),a.s)
            fx.cloud(lobes,((100,109,120),(158,167,173),(210,219,221),(246,247,241)),
                     phase=math.tau*q.phase,detail=1.7,opacity=min(.85,.42+q.smoke*.45),
                     threshold=.12,softness=.19,ground=origin[1]+1.)
            a.local.image.alpha_composite(fx.image,tuple(round((p-o)*a.s) for p,o in zip(a.center,origin)))
        _part(c,'steam',at,(key,round(q.phase,4),round(q.smoke,3)),steam)
    return c.finish()


def _render_frame(row,i,n):
    src=MIRROR_OF.get(row,row);base,_=split_condition(src)
    sign=-1 if row in MIRROR_OF else 1
    q=pose(src,i,n)
    if base=='turnaround': yaw=TURN_YAWS[n-1-i if sign<0 else i]
    elif base=='boss_turnaround':
        # Reverse the sampled path exactly for the opposite turn; expression
        # uses the same local geometry rather than mirrored eye swapping.
        j=n-1-i if sign<0 else i
        yaw=BOSS_YAW*(1-2*j/max(1,n-1));q=pose(src,j,n)
    elif base=='donut': yaw=sign*(BOSS_YAW+360*i/n);q=replace(q,steer=sign*q.steer)
    elif base=='notice': yaw=sign*(SIDE_YAW+(BOSS_YAW-SIDE_YAW)*q.face)
    else: yaw=sign*(SIDE_YAW if base in ('idle','walk') else BOSS_YAW)
    return view_frame(q,yaw)


def render(out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=out_dir,frame_size=FRAME_SIZE,
                        auto_crop=False,actor_metadata=ACTOR_METADATA,body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
                        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,parts=True,
                        frame_transform_out=transform,track_parents=TRACK_PARENTS,tween_rows=TWEENS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,_render_frame,outputs,transform,out_dir,tween_rows=TWEENS,track_parents=TRACK_PARENTS)
    return [Path(outputs[k]) for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


def car_at_rest(c,g,*,gift=True):
    """Static prop uses the identical parked geometry, in the town canvas."""
    import numpy as np
    from PIL import Image
    image=view_frame(Pose(),SIDE_YAW,gift=gift)
    scale=c.k/2.;im=image.resize((round(image.width*scale),round(image.height*scale)),Image.Resampling.LANCZOS)
    layer=Image.new('RGBA',(c.W,c.H));layer.paste(im,(round(-c.o[0]*c.k),round((g-image.getbbox()[3]/2-c.o[1])*c.k)))
    arr=np.asarray(layer,dtype=np.float32);c.paint(arr[:,:,3]/255.,arr[:,:,:3])

TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
