"""Public-facing civilian robots, drawn as curved 2D paper-doll shells.

The four product designs share an articulated biped rig, not Scout's art.
Objective descriptions are character concepts, not implemented AI policies.
Yaw controls the stylized painted views and the joint projection; no extruded
prisms or shaded mesh faces are used. PartScene publishes the same parts used
for previews.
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
from ...chargen.geometry import View
from ...core.measure import body_metrics_for_box
from ._robot_defense import ATTACK_ROW, defense_preset, melee_binding, strike_pose

INK = '#252b3d'
JOINT = '#42485b'
RIM = '#78869a'
FACE = '#192b3e'
FRAME_SIZE = (144, 164)
GROUND = 153.
YAW = 42.
TURN_YAWS = (42., 31.5, 21., 10.5, 0., -10.5, -21., -31.5, -42.)
BASE_ROWS = [('idle', 8, 145), ('walk', 12, 90), ('talk', 8, 115),
             ('interact', 10, 110), ATTACK_ROW, ('hit', 5, 85), ('death', 7, 125),
             ('turnaround', len(TURN_YAWS), 50)]
MIRROR_OF = {row+'~mirrored': row for row, _, _ in BASE_ROWS}
ROWS = BASE_ROWS + [(row+'~mirrored', n, ms) for row, n, ms in BASE_ROWS]
LOOPS = {'idle', 'walk', 'talk'}
TWEENS = [row for row, _, _ in ROWS if MIRROR_OF.get(row, row) in LOOPS]


@dataclass(frozen=True)
class Civilian:
    target: str
    name: str
    role: str
    objective: str
    shell: str
    shadow: str
    gleam: str
    accent: str
    eye: str
    head: tuple[float, float]
    torso: tuple[float, float]
    leg: float
    arm: float
    style: str

    @property
    def context(self):
        return SimpleNamespace(TARGET_NAME=self.target, FRAME_SIZE=FRAME_SIZE, GROUND=GROUND)


ROBOTS = (
    Civilian('robot_usher', 'Usher', 'Concierge',
             'Guide visitors to their requested destination and make authorized arrangements.',
             '#eee6cf', '#b8a98e', '#fff9e9', '#3b8f88', '#a1ffe1',
             (45, 27), (38, 45), 43., 35., 'concierge'),
    Civilian('robot_index', 'Index', 'Administrative analyst',
             'Maintain accurate records and produce requested analyses.',
             '#c2cced', '#808fbc', '#edf3ff', '#6a61a9', '#adf2ff',
             (28, 39), (27, 48), 49., 35., 'analyst'),
    Civilian('robot_crema', 'Crema', 'Barista',
             'Prepare requested refreshments safely and deliver the correct order.',
             '#f2c7a0', '#c5816e', '#fff0d2', '#b85b50', '#ffe0a3',
             (37, 34), (44, 41), 35., 31., 'barista'),
    Civilian('robot_caliper', 'Caliper', 'Service technician',
             'Diagnose and repair assigned machinery within operating specifications.',
             '#a7c8bc', '#648e87', '#e6f6db', '#cf843c', '#dcffd1',
             (39, 27), (40, 45), 45., 38., 'technician'),
)


def smooth(c, points, fill, edge=INK, width=1.35):
    c.spline_polygon(points, fill, edge, width, steps=9)


def curve(c, points, color, width=1.1):
    c.spline_line(points, color, width, steps=8)


def lit(color, power):
    rgb = bytes.fromhex(color[1:])
    return '#'+''.join(f'{round(x*(.26+.74*power)):02x}' for x in rgb)


def mapped(points, sx, sy, dx=0., dy=0.):
    return [(x*sx+dx, y*sy+dy) for x,y in points]


def head_art(c, r, v, blink, talking, power, strain):
    # Hand-designed silhouettes. Proportions and the swept face panel turn
    # continuously; the panel is hidden on the back, not pasted on the camera.
    w,h=r.head; rx=w/2*(.82+.18*abs(v.c)); ry=h/2
    style=r.style
    if style=='analyst':
        outline=[(-.69,-.73),(-.26,-1),(.24,-.97),(.69,-.81),(.95,-.22),(.86,.40),(.41,.90),(-.16,1),(-.66,.76),(-.94,.18)]
    elif style=='technician':
        outline=[(-.90,-.54),(-.49,-.90),(.22,-.96),(.73,-.72),(1,-.18),(.86,.48),(.32,.90),(-.35,.95),(-.85,.55),(-1,.02)]
    elif style=='barista':
        outline=[(-.75,-.68),(-.18,-1),(.41,-.94),(.84,-.56),(1,.08),(.84,.66),(.30,.97),(-.34,.93),(-.84,.58),(-1,.04),(-.94,-.28)]
    else:
        outline=[(-.93,-.46),(-.55,-.84),(0,-1),(.62,-.84),(.97,-.35),(.95,.24),(.67,.68),(.20,.95),(-.22,.96),(-.68,.70),(-.96,.24)]
    smooth(c,mapped(outline,rx,ry),r.shell)
    # A small, graphic lower-shell cel shadow; no bevels or extruded polygons.
    smooth(c,mapped([(-.83,.26),(-.45,.69),(.28,.74),(.82,.30),(.72,.68),(.18,.88),(-.45,.83),(-.84,.52)],rx,ry),r.shadow,None)
    if style=='concierge':
        curve(c,mapped([(-.55,-.58),(-.12,-.86),(.36,-.82),(.66,-.55)],rx,ry),r.gleam,1.7)
    elif style=='analyst':
        curve(c,mapped([(-.48,-.72),(-.10,-.92),(.22,-.88)],rx,ry),r.gleam,1.35)
    elif style=='barista':
        curve(c,mapped([(-.62,-.56),(-.26,-.79),(.14,-.82)],rx,ry),r.gleam,1.45)
    else:
        curve(c,mapped([(-.64,-.52),(-.24,-.79),(.16,-.80),(.52,-.58)],rx,ry),r.gleam,1.5)
    if style=='analyst':
        # Painted cranial band, not an antenna or a separate Scout-like ear.
        curve(c,mapped([(-.70,-.59),(-.33,-.84),(.17,-.86),(.56,-.66)],rx,ry),r.accent,2.1)
        curve(c,mapped([(.16,-.92),(.46,-1.02),(.70,-.86)],rx,ry),r.accent,2.2)
    if v.c > -.18:
        # Graphic foreshortening keeps the eye display legible at 3/4 yaw.
        face_w=rx*(.76*max(.06,v.c)+.15)
        center=v.s*rx*.57
        fy=ry*.04
        if style=='concierge':
            mask=[(-1,-.36),(-.58,-.60),(.62,-.58),(1,-.28),(.94,.34),(.38,.56),(-.63,.54),(-.98,.18)]
        elif style=='analyst':
            mask=[(-1,-.30),(-.62,-.44),(.70,-.44),(1,-.13),(.90,.22),(.48,.42),(-.62,.40),(-.98,.12)]
        elif style=='technician':
            mask=[(-1,-.28),(-.63,-.44),(.68,-.45),(1,-.21),(.90,.14),(.42,.30),(-.46,.31),(-.92,.18)]
        else:
            mask=[(-1,-.18),(-.70,-.50),(.40,-.56),(.90,-.26),(1,.18),(.58,.56),(-.46,.60),(-.90,.30)]
        smooth(c,mapped(mask,face_w,ry,center,fy),FACE,INK,.95)
        # Eye shapes are 2D, not reflections on a 3D screen.
        lamp=lit(r.eye,power)
        if face_w>2.8:
            for sign in (-1,1):
                x=center+sign*face_w*.46
                y=fy-ry*.09
                ew=max(.5,face_w*.19)
                if blink or power<.14:
                    curve(c,[(x-ew,y),(x,y+.25),(x+ew,y)],lamp,1.05)
                elif style=='analyst':
                    smooth(c,[(x-ew,y-1.9),(x+ew,y-1.9+strain),(x+ew,y+1.9),(x-ew,y+1.9)],lamp,None)
                elif style=='technician':
                    # Diagnostic indicator apertures are narrow with squared ends.
                    smooth(c,[(x-ew,y-1.2),(x+ew,y-1.2),(x+ew,y+1.2),(x-ew,y+1.2)],lamp,None)
                elif style=='concierge':
                    c.oval((x,y),ew*1.04,2.55,lamp,None)
                    if power>.5:
                        c.disk((x-.18*ew,y-.45),max(.28,ew*.26),'#ffffff',None)
                else:
                    c.oval((x,y),ew,3.0 if style=='barista' else 2.15,lamp,None)
                    if power>.5:
                        c.oval((x-.25*ew,y-.65),max(.35,ew*.35),.65,'#ffffff',None)
            # A tiny status/speech line; role personalities read through eyes.
            mouth_y=fy+ry*.30
            if talking>.1:
                c.oval((center,mouth_y),max(.6,face_w*.13),.45+1.25*talking,lamp,None)
            elif style=='concierge':
                curve(c,[(center-face_w*.21,mouth_y-.25),(center,mouth_y+.55),(center+face_w*.21,mouth_y-.25)],lamp,1.0)
            elif style=='barista':
                curve(c,[(center-face_w*.17,mouth_y-.4),(center,mouth_y+.45),(center+face_w*.17,mouth_y-.4)],lamp,.9)
        # Small side sensor placed on the visible side. Paired, no asymmetry.
        if abs(v.s)>.33:
            x=-math.copysign(rx*.82,v.s)
            c.oval((x,1),rx*.16,ry*.30,r.shadow,INK,.9)
            c.oval((x,1),rx*.075,ry*.17,r.accent,None)
    else:
        smooth(c,mapped([(-.40,-.38),(.40,-.38),(.47,.28),(0,.48),(-.47,.28)],rx,ry),r.shadow,INK,.8)
        for y in (-.16,.0,.16):
            curve(c,mapped([(-.23,y),(0,y+.025),(.23,y)],rx,ry),JOINT,.8)
    if style=='barista':
        # Warm red forehead badge: a small coffee bean emblem, no generic hat.
        x=v.s*rx*.32 if v.c>0 else 0
        if v.c>.25:
            c.oval((x,-ry*.76),3.2,1.9,r.accent,None,angle=-22)
            curve(c,[(x-1.3,-ry*.81),(x,-ry*.76),(x+1.3,-ry*.71)],r.gleam,.6)
            for dx in (-3.4, 3.4):
                c.oval((x+dx,-ry*.62),1.15,2.0,r.accent,None)
    if style=='technician' and v.c>.12:
        curve(c,mapped([(-.44,-.70),(0,-.80),(.44,-.69)],rx,ry),r.accent,2.0)
        # Narrow chin seam gives the lower shell a distinct mechanical jaw.
        curve(c,mapped([(-.36,.63),(0,.73),(.36,.63)],rx,ry),JOINT,.85)
    if style=='concierge' and v.c>.18:
        # Gentle earcap ring, more public-facing than Scout's sensor dots.
        for sign in (-1,1):
            x=sign*rx*.77
            c.oval((x,-ry*.08),rx*.09,ry*.18,r.gleam,INK,.7)
            c.oval((x,-ry*.08),rx*.05,ry*.10,r.accent,None)


def torso_art(c,r,v):
    w,h=r.torso; rx=w/2*(.80+.20*abs(v.c)); ry=h/2
    style=r.style
    # Distinct sculpted outer shells, each narrowing to an actual pelvis.
    if style=='concierge':
        contour=[(-.54,-.98),(.56,-.98),(.98,-.66),(.86,-.12),(.56,.42),(.61,.80),(0,1),(-.61,.80),(-.56,.42),(-.86,-.12),(-.98,-.66)]
    elif style=='analyst':
        contour=[(-.36,-1),(.36,-1),(.84,-.76),(.84,-.32),(.44,.22),(.37,.70),(0,1),(-.37,.70),(-.44,.22),(-.84,-.32),(-.84,-.76)]
    elif style=='barista':
        contour=[(-.50,-.94),(.50,-.94),(.88,-.64),(1,.10),(.86,.67),(.46,.97),(-.46,.97),(-.86,.67),(-1,.10),(-.88,-.64)]
    else:
        contour=[(-.52,-1),(.52,-1),(.97,-.72),(.97,-.28),(.67,.19),(.62,.68),(.24,.94),(-.24,.94),(-.62,.68),(-.67,.19),(-.97,-.28),(-.97,-.72)]
    smooth(c,mapped(contour,rx,ry),r.shell)
    smooth(c,mapped([(-.65,.10),(-.34,.57),(0,.73),(.48,.47),(.69,.15),(.54,.71),(0,.88),(-.54,.71)],rx,ry),r.shadow,None)
    if v.c>.13:
        dx=v.s*rx*.35
        fx=rx*(.70*v.c+.17)
        def p(points):return mapped(points,fx,ry,dx)
        if style=='concierge':
            # Sculpted teal uniform panels and small wayfinding badge.
            smooth(c,p([(-.92,-.68),(-.42,-.69),(-.16,-.04),(-.08,.70),(-.61,.68),(-.80,.02)]),r.accent,INK,.65)
            smooth(c,p([(.92,-.68),(.42,-.69),(.16,-.04),(.08,.70),(.61,.68),(.80,.02)]),r.accent,INK,.65)
            curve(c,p([(-.05,-.78),(-.04,-.30),(-.02,.22)]),r.gleam,1.0)
            x,y=p([(.48,-.38)])[0]
            c.disk((x,y),2.6,'#f8db90',INK,.6)
            curve(c,[(x-1,y),(x,y-1),(x+1,y)],'#76582d',.65)
        elif style=='analyst':
            smooth(c,p([(-.88,-.68),(-.44,-.81),(0,-.23),(.44,-.81),(.88,-.68),(.57,.58),(0,.74),(-.57,.58)]),r.accent,INK,.65)
            curve(c,p([(0,-.22),(0,.24),(0,.61)]),r.gleam,.8)
            smooth(c,p([(-.16,-.62),(.16,-.62),(.28,.46),(-.28,.46)]),r.gleam,INK,.35)
            x,y=p([(.48,-.45)])[0]
            c.oval((x,y),2.2,3.3,r.gleam,INK,.5)
        elif style=='barista':
            # Apron-like warm red fitted front shell, cream pocket.
            smooth(c,p([(-.58,-.69),(.58,-.69),(.69,-.15),(.91,.61),(.39,.83),(-.39,.83),(-.91,.61),(-.69,-.15)]),r.accent,INK,.7)
            curve(c,p([(-.35,.21),(0,.26),(.35,.21)]),r.gleam,1.25)
            curve(c,p([(-.33,-.69),(-.59,-.94)]),r.accent,2.)
            curve(c,p([(.33,-.69),(.59,-.94)]),r.accent,2.)
            smooth(c,p([(-.17,.18),(.17,.18),(.17,.42),(-.17,.42)]),'#fff0d2',INK,.35)
        else:
            smooth(c,p([(-.70,-.72),(.70,-.72),(.77,-.23),(.47,.04),(-.47,.04),(-.77,-.23)]),r.accent,INK,.7)
            for i in (-1,0,1):
                x,y=p([(i*.23,-.38)])[0]
                c.disk((x,y),1.4,r.gleam,INK,.5)
            curve(c,p([(-.52,.33),(0,.40),(.52,.33)]),JOINT,1.4)
            curve(c,p([(-.48,-.02),(-.08,.24),(.31,.12)]),r.gleam,1.0)
        curve(c,p([(-.45,.90),(0,.94),(.45,.90)]),JOINT,.9)
    elif v.c<-.15:
        smooth(c,mapped([(-.43,-.59),(.43,-.59),(.54,.1),(0,.42),(-.54,.1)],rx,ry),r.shadow,INK,.85)
        for y in (-.36,-.16,.04):
            curve(c,mapped([(-.25,y),(0,y+.025),(.25,y)],rx,ry),JOINT,.9)
    curve(c,mapped([(-.75,-.66),(-.59,-.81),(-.37,-.85)],rx,ry),r.gleam,1.3)


def socket(c, name, at, radius, r, cap=False):
    with c.part(name, at=at, key=('socket',radius,cap)):
        c.disk((0,0),radius,JOINT,INK,.9)
        c.disk((0,0),radius*.66,r.accent if cap else RIM,INK,.6)
        if cap: c.oval((-radius*.15,-radius*.18),radius*.22,radius*.13,r.gleam,None)


def shell_segment(c,name,a,b,width,r,kind):
    """A tapered 2D shell around the projected segment, with a dark joint gap."""
    length=max(.8,math.hypot(b[0]-a[0],b[1]-a[1])); q=length/2
    theta=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
    with c.part(name,at=((a[0]+b[0])/2,(a[1]+b[1])/2),degrees=theta,
                key=('shell',kind,round(length,3),width)):
        c.poly([(-q,-width*.48),(q,-width*.43),(q,width*.43),(-q,width*.48)],JOINT,INK,.75)
        x=q*.82
        taper=.88 if kind in ('shin','forearm') else .65
        smooth(c,[(-x,-width*.73),(-x*.42,-width),(x*.52,-width*taper),(x,-width*.51),
                  (x,width*.51),(x*.50,width*taper),(-x*.42,width),(-x,width*.73)],r.shell,INK,1.0)
        curve(c,[(-x*.69,width*.52),(0,width*.70*taper),(x*.65,width*.41)],r.shadow,1.2)
        curve(c,[(-x*.60,-width*.61),(0,-width*.68),(x*.44,-width*.51)],r.gleam,.9)
        if kind=='forearm' and r.style=='technician':
            curve(c,[(x*.27,-width*.74),(x*.35,0),(x*.27,width*.72)],r.accent,1.6)


def foot_art(c,r,v):
    # Rounded shoe-like foot shell; front toe shifts with facing.
    toe=5.8*v.s; rx=6.5+2.1*abs(v.s)
    smooth(c,[(-rx*.69,-2.5),(toe*.4,-4.8),(toe+rx*.63,-1.8),
              (toe+rx*.74,3.9),(toe*.35,5.7),(-rx*.82,4.7),(-rx,1.5)],r.shell,INK,1.05)
    curve(c,[(-rx*.75,3.6),(toe*.25,4.5),(toe+rx*.56,3.3)],r.accent,1.9)


def hand_art(c,r,opened):
    # Rounded mitten-gripper with thumb and one flexible finger seam.
    if r.style=='concierge':
        smooth(c,[(-2.8,-4.6),(2.4,-4.2),(4.1,-.9),(4.2,3.0),(2.0,5.8),(-1.2,6.1),(-4.0,3.5),(-4.2,-.2)],r.shell,INK,.95)
        if opened:
            smooth(c,[(-2.8,-1.0),(-6.5,-1.4),(-7.0,1.1),(-3.7,3.7),(-2.0,1.8)],r.shell,INK,.8)
    elif r.style=='analyst':
        smooth(c,[(-2.0,-4.0),(2.2,-4.0),(4.0,-1.0),(4.0,3.0),(1.2,5.4),(-2.0,5.0),(-4.0,2.2),(-3.8,-.5)],r.shell,INK,.9)
    elif r.style=='barista':
        smooth(c,[(-2.8,-4.6),(2.8,-4.1),(4.5,-.8),(4.7,4.0),(1.8,6.3),(-2.6,5.6),(-4.6,2.8),(-4.0,-.2)],r.shell,INK,.95)
    else:
        smooth(c,[(-2.4,-4.0),(2.6,-4.0),(4.4,-1.0),(4.4,3.7),(1.8,6.2),(-2.6,5.4),(-4.7,2.8),(-4.2,-.3)],r.shell,INK,.95)
        if opened:
            smooth(c,[(-2.4,-1.0),(-5.0,-1.2),(-5.4,1.0),(-3.2,3.0),(-1.8,1.5)],r.shell,INK,.75)
    curve(c,[(-2.1,2),(0,2.5),(2.3,2)],r.shadow,.85)


def gear_art(c,r,v,work):
    if r.style=='analyst':
        # Handheld tablet, softly rounded and graphic, not a body block.
        smooth(c,[(-7,-10),(5,-11),(8,-8),(8,7),(5,10),(-6,10),(-8,7),(-8,-7)],JOINT,INK,1.0)
        smooth(c,[(-5,-7),(5,-7),(5,6),(-5,6)],'#8eb7ce',None)
        curve(c,[(-3,3),(-1,0),(1,1),(4,-4)],'#304d80',1.15)
        c.disk((0,8),.8,r.gleam,None)
    elif r.style=='barista':
        # Cup plus handle and a little rising steam during service.
        c.oval((5,-1),3.8,4.1,r.gleam,INK,.85)
        c.oval((5,-1),1.75,2.1,JOINT,None)
        smooth(c,[(-6,-6),(5,-6),(4,4),(1,6),(-3,5),(-5,2)],'#fff0d2',INK,.9)
        c.oval((-.5,-5.9),5.7,1.9,'#724d42',INK,.7)
        curve(c,[(-4.4,-1),(-.3,0),(4.0,-1)],r.accent,1.6)
        if work>.25:
            curve(c,[(-2,-8),(-3,-10),(-1,-13)],r.gleam,1.)
            curve(c,[(2,-8),(3,-11),(2,-15)],r.gleam,.9)
    else:
        # Compact open-ended spanner with rounded outline.
        smooth(c,[(-2,10),(-3,6),(-2,-5),(-6,-9),(-5,-13),(-2,-10),(2,-10),(5,-13),(6,-9),(2,-5),(3,6),(2,10)],'#b3c6c5',INK,.9)
        c.disk((0,7),1.2,JOINT,None)


def shoulder_radius(r):
    if r.style=='analyst': return 4.3
    if r.style=='concierge': return 5.8
    if r.style=='barista': return 5.0
    return 5.6


def arm_widths(r):
    if r.style=='analyst': return (3.5, 3.35)
    if r.style=='concierge': return (4.7, 4.15)
    if r.style=='barista': return (4.2, 3.95)
    return (4.9, 4.45)


def arm_pose(r, sign, a, walk, gesture, dead):
    """Cleaner, less cross-body civilian arm pose."""
    has_gear = sign < 0 and r.style != 'concierge'
    g = gesture if has_gear else .28 * gesture
    side = -1 if sign < 0 else 1
    swing = math.sin(a + (math.pi if sign < 0 else 0)) if walk else 0.
    rest_side = 3.2 if r.style == 'analyst' else 3.6 if r.style == 'barista' else 3.9 if r.style == 'concierge' else 4.2
    work_side = 5.3 if r.style == 'analyst' else 5.7 if r.style == 'barista' else 6.0
    lateral = side * (work_side if has_gear else rest_side) + (2.1 if has_gear else 1.2) * side * g
    # Keep the work hand forward, but not so much that it slices across the torso.
    forward = (10.0 if has_gear else 4.0) + (8.6 if has_gear else 3.0) * g + (4.0 if has_gear else 3.0) * swing
    drop = r.arm * (.90 if has_gear else .97) - r.arm * (.34 if has_gear else .18) * g
    if walk:
        drop -= 1.1 * max(0., swing)
    if dead:
        drop += 2 * dead
    return has_gear, g, lateral, drop, forward


def arm_depth_key(v, shoulder, elbow, hand, gear=None):
    """Sort by articulated depth rather than only by shoulder side."""
    values = [v.depth(shoulder), v.depth(elbow), v.depth(hand)]
    if gear is not None:
        values.append(v.depth(gear))
    return sum(values) / len(values)


def leg_widths(r):
    if r.style=='analyst': return (4.0, 3.55)
    if r.style=='concierge': return (4.8, 4.15)
    if r.style=='barista': return (4.4, 3.95)
    return (5.15, 4.45)


def metadata(r):
    return {'actor':{'character_id':'npc_'+r.target,'display_name':r.name},
            'body':{'body_plan':'HumanoidBiped','body_kind':'Standard','mass_class':'Medium',
                    'locomotion_hint':'Walk','traits':['machine','civilian_robot',r.style]},
            'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
            'tags':['townsfolk','machine','peaceful','civilian_robot'],
            'authoring_description':f'{r.role} robot. Proposed objective: {r.objective}',
            'actions':{'default_preset':defense_preset(r.target,'civilian_robot')},
            'animation_bindings':{'action.melee.primary':melee_binding(r.target), **{key:{'animation':row,'events':[]} for key,row in (
                ('default','idle'),('locomotion.walk','walk'),('locomotion.turnaround','turnaround'),
                ('interaction.talk','talk'),('interaction.use','interact'),('combat.hurt','hit'),('combat.death','death'))}}}


TRACK_PARENTS={'head':'neck','neck':'torso','pelvis':'torso','equipment':'right_hand'}
for label in ('left','right'):
    for upper,j,lower,end,parent in [('upper_arm','elbow','forearm','hand','shoulder'),
                                     ('thigh','knee','shin','foot','hip')]:
        TRACK_PARENTS.update({f'{label}_{upper}':f'{label}_{parent}',f'{label}_{j}':f'{label}_{upper}',
                              f'{label}_{lower}':f'{label}_{j}',f'{label}_{end}':f'{label}_{lower}'})
    TRACK_PARENTS[label+'_shoulder']='torso'
    TRACK_PARENTS[label+'_hip']='pelvis'


def view_frame(r,row='idle',i=0,n=8,yaw=0.):
    t=i/max(1,n if row in LOOPS else n-1)
    a=math.tau*t
    strike=strike_pose(row,t)
    walk=row=='walk'; talk=row=='talk'; use=row=='interact'
    work=math.sin(math.pi*t)**2 if use else 0.
    gesture=work if use else (.27+.24*math.sin(a)) if talk else 0.
    hit=math.sin(math.pi*t) if row=='hit' else 0.
    dead=t*t*(3-2*t) if row=='death' else 0.
    power=max(0.,1-.72*hit-dead)
    blink=(row=='idle' and i==5) or hit>.50 or dead>.65
    bob=-1.6*abs(math.sin(a)) if walk else .55*math.sin(a) if row=='idle' else 0.
    tilt=1.7*math.sin(a) if walk else -12*hit+19*dead
    tilt+=math.sin(math.radians(yaw))*(9*strike.extension-5*strike.windup)
    v=View('civilian_2d',yaw,'Civilian robot',pitch=4.)
    c=PartScene(r.context,subpixel=True)
    w,h=r.torso; hw,hh=r.head
    rad=math.radians(tilt)
    center=(FRAME_SIZE[0]/2,GROUND-(h/2+r.leg+7)+bob+7*dead)
    def body(q):
        x,y=v.project(q)
        return (center[0]+x*math.cos(rad)-y*math.sin(rad),center[1]+x*math.sin(rad)+y*math.cos(rad))
    key=round(yaw,3)
    def part(name,point,draw,cache,angle=None):
        with c.part(name,at=body(point),degrees=tilt if angle is None else angle,key=cache):
            if not c.cached: draw(c)
    def chain(root,offset,lengths,bend):
        lateral,drop,forward=offset
        reach=max(.001,math.hypot(lateral,forward))
        j,e=two_bone_ik_points((0.,0.),(reach,drop),*lengths,bend=bend,fold_margin=.35,extension_margin=.6)
        def q(p):return (root[0]+p[0]*lateral/reach,root[1]+p[1],root[2]+p[0]*forward/reach)
        return q(j),q(e)
    def leg(sign):
        label='left' if sign>0 else 'right'
        a2=a+(math.pi if sign>0 else 0)
        step=math.sin(a2)*10 if walk else 0.
        lift=max(0.,math.cos(a2))*8 if walk else 0.
        hip=(sign*w*.17,h/2-2,0.)
        knee,ankle=chain(hip,(sign*2.3,r.leg-lift-bob-7*dead,3+step),(r.leg*.54,r.leg*.53),1.)
        p,q,s=map(body,(hip,knee,ankle))
        thigh_w, shin_w = leg_widths(r)
        socket(c,label+'_hip',p,4.2,r)
        shell_segment(c,label+'_thigh',p,q,thigh_w,r,'thigh')
        socket(c,label+'_knee',q,3.4,r)
        shell_segment(c,label+'_shin',q,s,shin_w,r,'shin')
        part(label+'_foot',(ankle[0],ankle[1]+2.5,ankle[2]+3),lambda c:foot_art(c,r,v),('foot',key))
    def arm_geometry(sign):
        label='left' if sign>0 else 'right'
        shoulder=(sign*w*.45,-h*.34,0.)
        has_gear, g, lateral, drop, forward = arm_pose(r, sign, a, walk, gesture, dead)
        active_sign=-1 if r.style=='concierge' else 1
        if row==ATTACK_ROW[0] and sign==active_sign:
            lateral=sign*(4+3*strike.windup-2*strike.extension)
            drop=r.arm*(.97-.70*strike.extension-.55*strike.windup)
            forward=4+r.arm*(.86*strike.extension-.36*strike.windup)
            g=0. # Closed gripper on the strike, no cup/tablet as a weapon.
        elbow,hand=chain(shoulder,(lateral,drop,forward),(r.arm*.53,r.arm*.54),-1.)
        gear=None
        if has_gear:
            hx,hy,hz=hand
            offset=(0., -1.6 if r.style=='barista' else -2.3 if r.style=='analyst' else 5.2, 2.6)
            gear=(hx+offset[0],hy+offset[1],hz+offset[2])
        return {'label':label,'shoulder':shoulder,'elbow':elbow,'hand':hand,'gear':gear,
                'g':g,'has_gear':has_gear,'depth':arm_depth_key(v, shoulder, elbow, hand, gear)}

    def draw_arm(info):
        label=info['label']
        p,q,s=map(body,(info['shoulder'],info['elbow'],info['hand']))
        upper_w, fore_w = arm_widths(r)
        socket(c,label+'_shoulder',p,shoulder_radius(r),r,cap=True)
        shell_segment(c,label+'_upper_arm',p,q,upper_w,r,'upper_arm')
        socket(c,label+'_elbow',q,3.1,r)
        shell_segment(c,label+'_forearm',q,s,fore_w,r,'forearm')
        part(label+'_hand',info['hand'],lambda c:hand_art(c,r,info['g']>.16),('hand',info['g']>.16))
        if info['has_gear'] and info['gear'] is not None:
            # Gear is anchored to the hand, including during the work gesture.
            part('equipment',info['gear'],
                 lambda c:gear_art(c,r,v,work),('gear',key,work>.25),angle=tilt+(-9 if r.style=='analyst' else 0))
    signs=sorted((-1,1),key=lambda s:v.depth((s,0,0)))
    leg(signs[0]);leg(signs[1])
    arms=sorted((arm_geometry(-1), arm_geometry(1)), key=lambda info: info['depth'])
    draw_arm(arms[0])
    part('pelvis',(0,h/2-1,0),lambda c:c.oval((0,0),w*.24,6,JOINT,INK,1.),('pelvis',key))
    part('torso',(0,0,0),lambda c:torso_art(c,r,v),('torso',key))
    part('neck',(0,-h/2-2,0),lambda c:c.oval((0,0),6,5,JOINT,INK,1.),('neck',key))
    part('head',(0,-h/2-hh/2-3,1.5),
         lambda c:head_art(c,r,v,blink,abs(math.sin(2*a)) if talk else 0.,power,hit),
         ('head',key,blink,round(power,3),round(abs(math.sin(2*a)),3) if talk else 0.,round(hit,3)))
    draw_arm(arms[1])
    return c.finish(ground_lock=True)


def _render_frame(r,row,i,n):
    source=MIRROR_OF.get(row,row)
    yaw=TURN_YAWS[n-1-i if row in MIRROR_OF else i] if source=='turnaround' else (-YAW if row in MIRROR_OF else YAW)
    return view_frame(r,source,i,n,yaw)


def render_robot(r,out_dir,**opts):
    out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    def frame(row,i,n):return _render_frame(r,row,i,n)
    box=view_frame(r,yaw=YAW).getbbox()
    parents={k:v for k,v in TRACK_PARENTS.items() if k!='equipment' or r.style!='concierge'}
    outputs=build_sheet(target=r.target,rows=ROWS,render_fn=frame,out_dir=out_dir,
        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=metadata(r),sits_on_ground=True,
        body_metrics_fn=lambda w,h:body_metrics_for_box(box,w,h),
        animation_key_map={row:row for row,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
        parts=True,frame_transform_out=transform,track_parents=parents,tween_rows=TWEENS)
    parts=publish_rig_flipbook(r.target,ROWS,frame,outputs,transform,out_dir,tween_rows=TWEENS,track_parents=parents)
    return [Path(outputs[k]) for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


def _target(r):
    def render(out_dir,**opts):return render_robot(r,out_dir,**opts)
    return {'render':render,'actor_metadata':metadata(r)}


TARGETS={r.target:_target(r) for r in ROBOTS}
