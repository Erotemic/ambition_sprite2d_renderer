"""Card Shark, a Western gambler with the anatomy of the Loan Shark.

The hat, vest, limbs, tail, face and cards are separate runtime tracks.
The card stays in the throwing hand until the release pose. Game content
owns the projectile spawn, attack timing and damage.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path
from types import SimpleNamespace
import sys

from ...authoring.skeleton import two_bone_ik_points
from ...core.measure import body_metrics_for_box
from . import _shark_anatomy as S
from ...authoring.rig import add, frame_phase as phase, rotate_point as rot
from ...authoring.rig import smooth_track as track, smoothstep as smooth
from ...authoring.part_scene import PartScene

TARGET_NAME = 'card_shark'
FRAME_SIZE = (340, 270)
CX, GROUND = 166., 248.
BODY_BOX = (125, 37, 207, 249)
BASE_ROWS = [('idle',12,110), ('walk',12,80), ('talk',8,110),
             ('gesture',8,100), ('notice',6,90), ('windup',6,80),
             ('attack_side',14,70), ('attack_bite',14,70), ('hit',6,85), ('death',10,100),
             ('death_idle',1,200), ('turnaround',5,120)]
MIRROR_OF = {row+'~mirrored':row for row,_,_ in BASE_ROWS}
ROWS = BASE_ROWS + [(row+'~mirrored',n,ms) for row,n,ms in BASE_ROWS]
LOOPS = {'idle','walk','talk','windup','death_idle'}
TWEEN_ROWS = [r for r,_,_ in ROWS if MIRROR_OF.get(r,r) in LOOPS-{'death_idle'}]
YAW = (-90,-45,0,45,90)
RELEASE_PHASE = .43
FLICK_KEYS = ((0., -1.), (.23, -1.), (RELEASE_PHASE, 1.), (.58, 1.), (.84, 0.), (1., 0.))
TRAITS = ['enemy','western','shark','gambler']
ACTOR_METADATA = {
    'actor': {'character_id':TARGET_NAME,'display_name':'Card Shark'},
    'body': {'body_plan':'Biped','body_kind':'Standard','mass_class':'Heavy',
             'locomotion_hint':'Walk','traits':TRAITS},
    'visual': {'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
    'tags': TRAITS,
    'authoring_description': 'A literal card shark, an anthropomorphic shark in the style of a Western saloon gambler. Shares head, jaw, tail and hand anatomy with Loan Shark. A wide gambler hat, wine-red waistcoat, rolled ivory sleeves, boots and a deck of playing cards distinguish him from the lender.',
    'gameplay_description': 'A saloon gambler enemy with both a ranged card flick and a lunging bite. The projectile and hit logic are still game-owned, but the authored clips now separate the ranged throw from the melee chomp.',
    'animation_bindings': {
        'default': {'animation':'idle','events':[]},
        'locomotion.walk': {'animation':'walk','events':[]},
        'interaction.talk': {'animation':'talk','events':[]},
        'locomotion.turnaround': {'animation':'turnaround','events':[]},
        'action.ranged.primary': {'animation':'attack_side','events':[
            {'t': RELEASE_PHASE, 'event': 'projectile_release', 'source': 'card_shark.playing_card'}]},
        'action.melee.primary': {'animation':'attack_bite','events':[
            {'t': 0.36, 'event': 'hitbox_active_start', 'source': 'card_shark.chomp'},
            {'t': 0.57, 'event': 'hitbox_active_end', 'source': 'card_shark.chomp'}]},
        'combat.hurt': {'animation':'hit','events':[]},
        'combat.death': {'animation':'death','events':[]},
    },
}
INK = '#272532'
HAT = '#383034'; HAT_D = '#241e28'; HAT_L = '#625052'
VEST = '#833b43'; VEST_D = '#522d39'; VEST_L = '#b45850'
LINEN = '#ead6ac'; LINEN_D = '#bba78c'; LINEN_L = '#fff0cf'
PANTS = '#44424b'; PANTS_D = '#302c39'; PANTS_L = '#69636a'
BOOT = '#543a32'; BOOT_D = '#382b2b'; BOOT_L = '#906449'
GOLD = '#d5a658'; GOLD_L = '#f2d599'
RED = '#aa3744'; CARD = '#fff3d8'; CARD_BACK = '#345962'


@dataclass(frozen=True)
class Throw:
    flick: float = 0.
    card_visible: bool = True


def sample_throw(t):
    """Sample the card and wrist channels at a normalized throw phase."""
    return Throw(track(t, FLICK_KEYS), t < .41 or t > .88)


@dataclass(frozen=True)
class Pose:
    bob: float = 0.
    lean: float = 0.
    neck: float = 0.
    jaw: float = 2.
    mood: float = -.05
    blink: float = 0.
    gait: float = 0.
    stride: float = 0.
    throw: Throw = Throw()
    attack_step: float = 0.
    flourish: float = 0.
    slump: float = 0.
    lunge: float = 0.


def pose(row,i,n):
    t=phase(i,n,row in LOOPS); p=math.tau*t
    if row=='idle':
        return Pose(bob=1.4*math.sin(p),lean=2,blink=max(0.,math.cos(p-4.7))**30,
                    flourish=.1*math.sin(p))
    if row=='walk':
        return Pose(bob=-2.5*abs(math.sin(p)),lean=7,gait=t,stride=1,
                    flourish=.12*math.cos(p))
    if row=='talk':
        return Pose(bob=math.sin(p),lean=2,jaw=(2,8,12,4,9,13,3,2)[i%8],
                    flourish=.35+.16*math.sin(p))
    if row=='gesture':
        k=math.sin(math.pi*t)
        return Pose(lean=-4*k,neck=4*k,jaw=3+5*k,flourish=k)
    if row=='notice':
        k=math.sin(math.pi*t/2)
        return Pose(bob=-3*k,lean=-7*k,neck=-5*k,mood=.65*k,flourish=.4*k)
    if row=='attack_side':
        throw = sample_throw(t)
        step = max(0., throw.flick)
        body = Pose(bob=track(t,[(0,3),(.23,3),(RELEASE_PHASE,-3),(1,0)]),
                    lean=track(t,[(0,-12),(.23,-12),(RELEASE_PHASE,15),(.59,12),(1,2)]),
                    neck=-3+5*step,mood=.8-.7*t,jaw=2+4*step,
                    attack_step=step,flourish=-.3*(1-t))
        return replace(body, throw=throw)
    if row in ('windup','attack_bite'):
        if row == 'windup':
            t = phase(min(i, 3), 14, False)
        bite=track(t,[(0,0),(.18,.35),(.34,1.0),(.52,.85),(.76,.2),(1,0)])
        return Pose(bob=track(t,[(0,3),(.18,4),(.34,18),(.58,15),(1,0)]),
                    lean=track(t,[(0,-13),(.18,-13),(.34,29),(.52,25),(.82,3),(1,2)]),
                    neck=track(t,[(0,-5),(.22,-8),(.34,9),(.52,4),(.82,0),(1,0)]),
                    jaw=track(t,[(0,16),(.18,28),(.34,36),(.52,7),(.76,3),(1,2)]),
                    mood=.8-.55*t,flourish=track(t,[(0,-.22),(.34,-.5),(.76,-.12),(1,0)]),
                    throw=Throw(card_visible=False),
                    lunge=track(t,[(0,0),(.2,0),(.34,1.0),(.58,.75),(.84,.15),(1,0)]))
    if row=='hit':
        k=math.sin(math.pi*t)
        return Pose(bob=4*k,lean=-19*k,neck=-9*k,jaw=2+15*k,mood=.6*k,
                    blink=k,flourish=-.5*k)
    if row in ('death','death_idle'):
        k=smooth(t) if row=='death' else 1.
        return Pose(bob=42*k,lean=-81*k,neck=5*k,jaw=2+10*k,blink=k,
                    slump=k,flourish=-k,throw=Throw(card_visible=k<.55))
    return Pose(lean=2)


class SharkPaint:
    """Adapt the shark family painter to the part scene's drawing interface."""
    def __init__(self,c,face=1.,width=1.):
        self.c=c; self.face=face; self.width=width
    def point(self,p):return (p[0]*self.face*self.width,p[1])
    def poly(self,p,col,e=S.INK,w=2):self.c.poly([self.point(v) for v in p],col,e,w)
    def shape(self,p,col,e=S.INK,w=2):self.poly(S.bez(p),col,e,w)
    def line(self,p,col=S.INK,w=1.5):self.c.line([self.point(v) for v in p],col,w)
    def curve(self,p,col=S.INK,w=1.5):self.line(S.bez(p),col,w)
    def oval(self,x,y,rx,ry,col,e=S.INK,w=1.5,angle=0):
        self.c.oval(self.point((x,y)),rx*self.width,ry,col,e,w,angle*self.face)


def _shape(c,p,col,edge=INK,w=1.8):c.poly(S.bez(p),col,edge,w)


def _torso(c,yaw):
    s=1 if yaw>=0 else -1
    front=math.cos(math.radians(yaw)); hw=32+5*front
    def P(x,y):return (s*x,y)
    def poly(p,col,e=INK,w=1.6):c.poly([P(*v) for v in p],col,e,w)
    def shape(p,col,e=INK,w=1.8):_shape(c,[P(*v) for v in p],col,e,w)
    def line(p,col,w=1.5):c.line([P(*v) for v in p],col,w)
    # Shirt behind a fitted waistcoat, with a rounded shoulder and a split hem.
    shape([(-12,-74),(-hw,-73),(-hw-5,-63),(-hw-4,-48),(-hw-2,-31),(-hw,-10),(-25,4),(-11,9),(12,10),(25,4),(hw,-15),(hw+4,-42),(hw+2,-58),(hw,-69),(14,-74),(4,-76),(-5,-76),(-9,-76),(-12,-74)],LINEN)
    shape([(-20,-72),(-29,-70),(-hw,-62),(-hw,-49),(-hw,-31),(-26,-10),(-27,6),(-17,14),(-8,16),(1,7),(7,16),(18,15),(28,8),(27,-11),(hw,-27),(hw,-47),(hw,-62),(29,-71),(16,-72),(10,-57),(5,-31),(0,-23),(-9,-34),(-12,-58),(-20,-72)],VEST)
    shape([(-31,-60),(-hw,-50),(-hw+3,-19),(-25,5),(-18,12),(-9,13),(-5,8),(-13,-13),(-17,-37),(-20,-54),(-25,-59),(-29,-62),(-31,-60)],VEST_D,None)
    poly([(-16,-73),(-8,-58),(-1,-67),(8,-58),(17,-73),(10,-76),(-9,-76)],LINEN_L)
    poly([(-11,-66),(-1,-62),(10,-67),(8,-56),(-1,-60),(-10,-55)],HAT_D)
    c.oval(P(-1,-62),3.4,3.0,VEST_L,INK,1.)
    # Piping, buttons and two welt pockets.
    line([(-19,-69),(-12,-44),(0,-23),(2,5)],GOLD,1.35)
    line([(16,-69),(11,-43),(0,-23)],GOLD,1.35)
    for yy in (-20,-10,0):c.disk(P(3,yy),2.5,GOLD,INK,1.)
    poly([(-23,-17),(-10,-17),(-10,-12),(-23,-12)],VEST_D)
    poly([(16,-17),(29,-17),(29,-12),(16,-12)],VEST_D)
    # The watch chain is attached at the pocket and middle button.
    line([(6,-10),(11,-4),(18,-2),(23,-12)],GOLD_L,1.4)
    # Diamond embroidery is small and does not imitate a second card.
    poly([(23,-45),(27,-39),(23,-33),(19,-39)],GOLD,None)
    poly([(23,-43),(25,-39),(23,-35),(21,-39)],VEST_D,None)
    line([(-27,4),(-16,8),(-10,5)],VEST_L,1.3)


def _hat(c,yaw):
    sign=1 if yaw>=0 else -1; front=math.cos(math.radians(yaw))
    def P(x,y):return (sign*x,y)
    def sh(p,col,e=INK,w=2):_shape(c,[P(*v) for v in p],col,e,w)
    def poly(p,col,e=INK,w=1.5):c.poly([P(*v) for v in p],col,e,w)
    # Wide flat gambler brim. The brim follows the head, not the screen.
    sh([(-51,-35),(-52,-41),(-44,-42),(-31,-40),(-12,-37),(20,-38),(42,-43),(52,-43),(60,-38),(54,-32),(42,-28),(16,-27),(-8,-28),(-28,-28),(-45,-31),(-51,-35)],HAT_D)
    sh([(-32,-38),(-33,-52),(-30,-65),(-25,-70),(-15,-75),(13,-75),(25,-69),(29,-62),(30,-49),(31,-39),(12,-34),(-15,-34),(-32,-38)],HAT)
    sh([(-29,-63),(-22,-71),(4,-72),(24,-67),(9,-66),(-10,-65),(-21,-62),(-25,-61),(-27,-62),(-29,-63)],HAT_L,None)
    poly([(-32,-48),(-16,-44),(12,-44),(30,-48),(31,-39),(12,-35),(-16,-35),(-32,-39)],VEST_D)
    c.line([P(-30,-47),P(-10,-43),P(15,-43),P(29,-46)],GOLD,1.6)
    x=14*(1-.6*front)
    poly([(x,-46),(x+7,-42),(x,-38),(x-7,-42)],GOLD,INK,1.)
    c.line([P(-44,-35),P(-23,-31),P(18,-31),P(46,-34)],HAT_L,1.6)


def _frontal_head(c,p,yaw):
    # Wide frontal jaw. In a quarter view the snout projects toward the
    # facing direction, and the far eye recedes behind the bridge.
    z=math.sin(math.radians(yaw)); dx=27*z
    def sh(points,col,e=S.INK,w=2):_shape(c,points,col,e,w)
    left=-36+min(0,dx*.65); right=36+max(0,dx*.65)
    sh([(-30,8),(left-6,-3),(-38,-22),(-27,-33),(-15,-43),(15,-43),(27,-33),(38,-22),(right+6,-3),(30,8),(19,20),(-19,20),(-30,8)],S.SKIN)
    sh([(-31,4),(-38,-4),(-33,-21),(-24,-30),(-22,-35),(-15,-39),(-10,-39),(-20,-26),(-25,-5),(-20,10),(-24,10),(-28,9),(-31,4)],S.SKIN_D,None)
    mouth_y=13+min(11,p.jaw*.4)
    sh([(-31,7),(-29,20),(-15,27+min(8,p.jaw*.3)),(dx,29+min(8,p.jaw*.3)),(18,28),(31,20),(right,7),(22,13),(-21,13),(-31,7)],S.BELLY)
    # Mouth follows the width of the snout, with teeth along its rim.
    c.poly([(-30,8),(-15,15),(dx,17),(17,15),(right,7),(25,mouth_y+6),(dx,mouth_y+10),(-21,mouth_y+6)],S.MOUTH,S.INK,1.2)
    sh([(-31,7),(-25,-4),(dx-13,-14),(dx+4,-13),(dx+19,-10),(right+2,-2),(right,6),(dx+20,12),(dx-9,17),(-31,7)],S.BELLY)
    for j in range(7):
        x=-25+j*(right+21)/6; y=10+5*math.sin(math.pi*j/6)
        c.poly([(x-3,y),(x+3,y),(x,y+4.6)],CARD,S.INK,.65)
    for side in (-1,1):
        near=(side*z<=0); rx=8.5 if near else 5.4+2*(1-abs(z))
        x=side*(25-4*abs(z))+dx*.18; y=-16-(0 if near else 2*abs(z))
        ry=max(1.,5.5*(1-.9*p.blink)-p.mood)
        c.oval((x,y),rx,ry,LINEN_L,S.INK,1.5)
        if p.blink<.8:
            c.oval((x+dx*.10,y),rx*.43,ry*.87,'#bb9454',S.INK,.8)
            c.oval((x+dx*.10,y),rx*.22,ry*.7,S.INK,None)
        c.line([(x-rx,y-6),(x,y-7),(x+rx,y-5+p.mood*3)],S.INK,2.)
        for j in range(3):
            gx=side*(32-j*3);c.line([(gx,1),(gx+side*.5,5),(gx-side,9)],S.SKIN_D,1.5)
        c.oval((dx+side*5,-4),1.55,1.05,S.SKIN_D,None)
    c.line([(-19,-31),(dx*.25,-36),(19,-31)],S.SKIN_L,2.2)


def _segment(c,name,a,b,kind,far,*,parent):
    length=math.dist(a,b); angle=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))-90
    l=round(length,3)
    with c.part(name,key=('segment',kind,far,l),at=a,degrees=angle,parent=parent):
        if kind in ('thigh','shin'):
            r=10 if kind=='thigh' else 8.1
            color=PANTS_D if far else PANTS; light=PANTS_L
        else:
            r=10.8 if kind=='upper' else 8.2
            color=LINEN_D if far else LINEN; light=LINEN_L
        _shape(c,[(-r,-3),(-r-2,4),(-r-1,l*.55),(-r*.7,l+2),(-r*.4,l+5),(r*.4,l+5),(r*.7,l+2),(r,l*.6),(r+1,3),(r,-3),(r,-7),(-r,-7),(-r,-3)],color)
        c.line([(-r+3,1),(-r+3,l*.55),(-r*.48,l-1)],light,1.7)
        if kind=='fore':
            c.poly([(-r*.83,l-11),(r*.83,l-11),(r*.7,l+1),(-r*.7,l+1)],LINEN_D,INK,1.2)
            c.line([(-r*.6,l-7),(r*.6,l-7)],LINEN_L,1.5)


# The shaft opening is local to the ankle-centered boot raster. Keep the
# attachment inside the rim so the trousers and boot overlap at every pitch.
BOOT_CUFF_INSERT = (0., -20.)


def _boot(c,face,far,width=1.):
    color = BOOT_D if far else BOOT
    if width == .54:
        # Front view: the shaft retains its actual width; only the long toe
        # foreshortens. A scaled profile would make the cuff narrower than
        # the trouser leg and expose the sides of the shin.
        _shape(c,[(-11,-24),(-12,-19),(-10,-11),(-9,-5),(-13,0),
                  (-13,5),(-10,9),(-4,10),(5,10),(11,9),(13,5),
                  (13,0),(9,-5),(10,-11),(12,-19),(11,-24),
                  (5,-25),(-5,-25),(-11,-24)],color)
        c.poly([(-11,-24),(-7,-22),(7,-22),(11,-24),
                (11,-20),(7,-18),(-7,-18),(-11,-20)],BOOT_L,INK,1.)
        c.line([(-6,-16),(0,-10),(6,-16)],GOLD,1.2)
        c.line([(-10,5),(0,6),(10,5)],BOOT_L,1.5)
        c.line([(-11,8),(-4,9),(5,9),(11,8)],INK,1.3)
        return
    p=SharkPaint(c,face,width)
    # Do not squeeze the shaft as much as the toe in three-quarter views.
    # The cuff has to enclose the full trouser leg in that view too.
    shaft=SharkPaint(c,face,max(.94,width))
    p.shape([(-9,-24),(-13,-14),(-9,-5),(-10,0),(-12,4),(-10,8),(-6,9),(3,9),(13,9),(21,7),(26,5),(26,0),(20,-3),(15,-4),(11,-4),(7,-7),(7,-15),(12,-21),(8,-24),(3,-25),(-4,-25),(-9,-24)],color,INK,1.7)
    shaft.shape([(-10,-24),(-13,-21),(-12,-16),(-10,-10),(-8,-7),
                 (8,-7),(9,-13),(11,-19),(12,-23),(7,-25),(0,-26),(-7,-25),(-10,-24)],color,INK,1.4)
    shaft.poly([(-10,-24),(-5,-22),(6,-22),(11,-24),(11,-20),
                (6,-18),(-5,-18),(-11,-20)],BOOT_L,INK,1.)
    p.line([(-8,6),(5,6),(22,4)],BOOT_L,1.5)
    shaft.line([(-6,-16),(1,-12),(6,-16)],GOLD,1.2)
    p.line([(2,-14),(5,-7),(13,-4)],BOOT_L,1.3)
    p.poly([(-11,6),(-5,6),(-5,10),(-12,10)],BOOT_D,INK,1.)
    # Small spur, attached to the heel.
    p.line([(-11,1),(-16,1)],GOLD,1.7)
    p.oval(-17,1,2.5,2.5,GOLD,INK,.8)


def _card(c,center,angle,red=True,back=False):
    def P(x,y):return add(center,rot((x,y),angle))
    def poly(p,col,e=INK,w=1.):c.poly([P(*v) for v in p],col,e,w)
    poly([(-8,-15),(7,-15),(9,-13),(9,13),(7,15),(-7,15),(-9,13),(-9,-13)],CARD)
    if back:
        poly([(-6,-12),(6,-12),(6,12),(-6,12)],CARD_BACK,None)
        poly([(0,-7),(4,0),(0,7),(-4,0)],GOLD_L,None)
        return
    color=RED if red else INK
    if red:poly([(0,-6),(4,0),(0,6),(-4,0)],color,None)
    else:
        poly([(0,-7),(5,-1),(4,3),(0,2),(-4,3),(-5,-1)],color,None)
        poly([(-1,1),(1,1),(2,5),(-2,5)],color,None)
    # Corner rank uses the letter A, painted as strokes to avoid font deps.
    for x,y,s in [(-5,-10,1),(5,10,-1)]:
        c.line([P(x-2*s,y+2*s),P(x,y-3*s),P(x+2*s,y+2*s)],color,.85)
        c.line([P(x-s,y),P(x+s,y)],color,.85)


def _arm(c,q,side,yaw,body,far):
    face=1 if yaw>=0 else -1
    flick = q.throw.flick
    # Anatomical right hand holds the deck. Left hand presents or throws.
    deck=side==1; root=body(side*24,-49,14 if far else -13)
    if deck: target=body(side*39,-15,20+4*q.flourish)
    else:
        target=body(side*(44+9*max(0,q.flourish)),-25-14*q.flourish+15*max(0,flick),
                    53+26*flick+8*q.flourish)
    if q.lunge:
        if deck:
            target=body(side*(30-8*q.lunge),-16-5*q.lunge,14-4*q.lunge)
        else:
            target=body(side*(28-6*q.lunge),-14-10*q.lunge,34-8*q.lunge)
    if q.slump: target=(root[0]+face*14, min(GROUND-11,root[1]+49))
    if abs(yaw)==90:
        bend = -face if deck else (face if flick > -0.2 else -face)
    elif abs(yaw)==45:
        bend = -1 if far else 1
    else:
        bend = side
    e,h=two_bone_ik_points(root,target,31,32,bend,fold_margin=.5,extension_margin=.5)
    name=f'arm_{side:+d}'
    fore, hand = name+'_fore', name+'_hand'
    _segment(c,name+'_upper',root,e,'upper',far,parent='torso')
    _segment(c,fore,e,h,'fore',far,parent=name+'_upper')
    c.bind(hand, h, parent=fore)
    # Hand tracks use a stable wrist pivot; the fingers cover the card edge.
    if deck:
        c.attach('deck', hand, degrees=-10*face)
        with c.part('deck',key=('deck',face)):
            for j in range(3):_card(c,(face*(8+j*2),-9-j),-8*face,back=True)
    elif q.throw.card_visible:
        c.attach('throw_cards', hand, degrees=face*(12+28*flick))
        with c.part('throw_cards',key=('fan',face,abs(flick)>.08)):
            if abs(flick)>.08:_card(c,(face*9,-10),-18*face,red=False)
            else:
                for j in range(3):_card(c,(face*(5+j*7),-14+j*2),face*(-25+20*j),red=j!=1)
    with c.part(hand,key=('hand',face,far)):
        S.draw_hand(SharkPaint(c,face),(0,0),0,not far)


def _leg(c,q,side,yaw,body,far):
    face=1 if yaw>=0 else -1; f=math.sin(math.radians(yaw));co=math.cos(math.radians(yaw))
    p=math.tau*q.gait+(math.pi if side>0 else 0)
    swing=-math.cos(p)*q.stride; lift=max(0,math.sin(p))*q.stride*12
    root=body(side*12,-1,0)
    x=CX+side*17*co+f*(side*(15-7*q.stride)+21*swing+9*q.attack_step+13*q.lunge)
    if q.slump:x+=face*(27+side*8)*q.slump
    foot=(x,GROUND-10-lift)
    toe_face=side if yaw==0 else face
    width=.54 if yaw==0 else .80 if abs(yaw)==45 else 1.
    boot_pitch = (-7*swing if q.stride else 0) + 4*q.lunge
    # Solve the leg to the ankle, not the top of the boot shaft. The boot's
    # painted origin is at ankle height; its cuff is above that origin.
    # End the visible trouser shin inside the cuff, leaving the boot at the
    # solved ankle. This preserves the authored standing height and foot gait.
    knee,ankle=two_bone_ik_points(root,foot,32,33,face,fold_margin=.5,extension_margin=.5)
    # The forward knee bend is foreshortened as the camera approaches a
    # front view; do not bend both legs sideways in the frontal artwork.
    mid=((root[0]+ankle[0])*.5,(root[1]+ankle[1])*.5)
    knee=add(mid,((knee[0]-mid[0])*abs(f),(knee[1]-mid[1])*abs(f)))
    cuff=add(ankle,rot(BOOT_CUFF_INSERT,boot_pitch))
    name=f'leg_{side:+d}'
    _segment(c,name+'_upper',root,knee,'thigh',far,parent='torso')
    _segment(c,name+'_lower',knee,cuff,'shin',far,parent=name+'_upper')
    with c.part(name+'_boot',key=('boot',toe_face,far,width),at=ankle,degrees=boot_pitch,parent=name+'_lower'):
        _boot(c,toe_face,far,width)


def view_frame(q,yaw):
    c=PartScene(sys.modules[__name__],subpixel=True)
    face=1 if yaw>=0 else -1; f=math.sin(math.radians(yaw));co=math.cos(math.radians(yaw))
    hip=(CX+18*f*q.slump + face*18*q.lunge*abs(f),GROUND-70+q.bob); tilt=q.lean*f
    c.bind('torso', hip, degrees=tilt)
    def body(u,y,z=0):return add(hip,rot((u*co+z*f,y),tilt))
    tail_at=body(0,-7,-17)
    # Shared tail geometry. Quarter and front views foreshorten the tail.
    with c.part('tail',key=('tail',yaw),at=tail_at,degrees=tilt*.25+5*math.sin(math.tau*q.gait)+40*face*q.slump,parent='torso'):
        S.draw_tail(SharkPaint(c,face,max(.22,abs(f))),SimpleNamespace(hip=(17,9),lean=0,tail=0))
    far_side=-1 if yaw>=0 else 1; near_side=-far_side
    _leg(c,q,far_side,yaw,body,True)
    if abs(yaw)==90:_arm(c,q,far_side,yaw,body,True)
    _leg(c,q,near_side,yaw,body,False)
    with c.part('dorsal_fin',key=('dorsal',yaw),at=body(0,-51,-20),degrees=tilt,parent='torso'):
        p=SharkPaint(c,face,max(.3,abs(f)))
        p.shape([(0,0),(-23,-15),(-27,-38),(-20,-60),(-14,-53),(-6,-35),(7,-22),(12,-12),(10,-3),(0,0)],S.SKIN_D)
        p.curve([(-19,-52),(-19,-39),(-9,-26),(-1,-19)],S.SKIN_L,1.6)
    with c.part('torso',key=('torso',yaw)):_torso(c,yaw)
    head_at=body(0,-84,6); head_angle=tilt+q.neck*f
    c.bind('head', head_at, degrees=head_angle, parent='torso')
    c.attach('hat', 'head')
    # Quantize expression art, not the rigid head transform, for part reuse.
    jp=round(q.jaw/2)*2; mp=round(q.mood*5)/5; bp=round(q.blink*5)/5
    with c.part('head',key=('head',yaw,jp,mp,bp)):
        p=SimpleNamespace(hip=(-6,84),lean=0,neck=0,jaw=jp,mood=mp,blink=bp)
        if abs(yaw)==90:S.draw_head(SharkPaint(c,face),p)
        else:_frontal_head(c,p,yaw)
    with c.part('hat',key=('hat',yaw)):_hat(c,yaw)
    if abs(yaw)<90:_arm(c,q,far_side,yaw,body,True)
    _arm(c,q,near_side,yaw,body,False)
    return c.finish(ground_lock=True)


def render_frame(row,i,n):
    left=row in MIRROR_OF; base=MIRROR_OF.get(row,row)
    yaw=YAW[n-1-i if left else i] if base=='turnaround' else -90 if left else 90
    return view_frame(pose(base,i,n),yaw)


def render(out_dir,**opts):
    from ...authoring.sheet_build import build_sheet
    from ...authoring.part_flipbook import publish_rig_flipbook

    out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True); transform={}
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=render_frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
        actor_metadata=ACTOR_METADATA,body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={r:r for r,_,_ in BASE_ROWS},mirror_of=MIRROR_OF,
        parts=True,pose_bodies='authored',frame_transform_out=transform,
        tween_rows=TWEEN_ROWS)
    parts=publish_rig_flipbook(TARGET_NAME,ROWS,render_frame,outputs,transform,out_dir,
        tween_rows=TWEEN_ROWS)
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')
            if outputs.get(k)]+list(parts.values())


def render_canonical(out_dir, **opts):
    from ...authoring.sheet_build import write_canonical

    return write_canonical(TARGET_NAME, ROWS, render_frame, out_dir, auto_crop=False)


TARGETS = {
    TARGET_NAME: {
        "render": render,
        "render_canonical": render_canonical,
        "actor_metadata": ACTOR_METADATA,
    },
}
