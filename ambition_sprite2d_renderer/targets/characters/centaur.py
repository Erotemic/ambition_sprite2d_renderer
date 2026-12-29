"""Woodland centaurs. Horse contacts, bow draw and human arms share one rig."""
from __future__ import annotations
from dataclasses import dataclass, replace
import math
from ._woodland_parts import (ImpScene, INK, GOLD, GOLD_L, LEATHER, LEATHER_L, LEATHER_D,
    add, sub, rot, mix, track, phase, local, limb, hoof, hand, turn_frame, metadata, publish, finish)
from ...core.curves import bezier
from ...authoring.common_draw import cartoon
from ...authoring.surface_gait import Gait

FRAME_SIZE=(400,320)
ORIGIN=(200,269)
BODY_BOX=(111,34,290,270)
ROWS=[('idle',8,100),('walk',12,80),('run',12,55),('turnaround',5,50),('notice',6,70),
      ('aim',10,60),('brain_windup',10,60),('shoot',10,45),('attack_side',12,55),
      ('hit',6,65),('death',12,80),('death_idle',1,200)]
ARROW_RELEASE = 3
WALK=Gait(34,.69,11); GALLOP=Gait(64,.43,23)

@dataclass(frozen=True)
class CentaurStyle:
    target:str='centaur'
    name:str='Woodland Centaur'
    coat:str='#a76d45'
    coat_light:str='#d49b67'
    coat_shade:str='#805039'
    skin:str='#bc8965'
    skin_light:str='#dfad84'
    skin_shade:str='#925e48'
    hair:str='#463334'
    hair_light:str='#805444'
    cloth:str='#426b58'
    cloth_light:str='#729178'
    cloth_shade:str='#304e42'
    long_hair:float=.75
    ornament:float=.7

WOODLAND=CentaurStyle()
RANGER=replace(WOODLAND,target='centaur_ranger',name='Trail Centaur',coat='#81736a',coat_light='#afa18a',coat_shade='#5f5654',skin='#996b51',skin_light='#c28c67',skin_shade='#704938',hair='#302d32',hair_light='#665451',cloth='#8c5542',cloth_light='#ba7956',cloth_shade='#633c35',long_hair=.2,ornament=.35)
TARGET_NAME=WOODLAND.target

def actor_metadata(s):
    return metadata(s.target,s.name,'Centauroid','Heavy','centaur_bow',
        ['fantasy','centaur','woodland','archer','npc'],
        'A woodland archer with a horse body, leather tack, a short tunic and a wooden bow.',
        'Walks or gallops, braces to draw a bow, and swats with it at close range.',ranged=True,active=.10,recover=.40)
ACTOR_METADATA=actor_metadata(WOODLAND)


def horse(c,s,p,view,angle=0):
    with c.part('barrel',p,key=view,degrees=angle):
        shape,poly,line,oval=local(c,p)
        if view=='side':
            shape((-84,-11),((-84,-38),(-57,-41),(-32,-30)),
                  ((-5,-25),(22,-36),(47,-37)),((76,-41),(83,-15),(75,10)),
                  ((69,29),(47,32),(30,24)),((4,19),(-12,30),(-46,27)),
                  ((-76,26),(-88,10),(-84,-11)),fill=s.coat,w=2.3)
            shape((-76,-15),((-74,-36),(-50,-32),(-31,-25)),((0,-16),(28,-29),(48,-29)),
                  ((57,-27),(50,-19),(35,-18)),((1,-12),(-32,-15),(-58,-9)),((-67,-7),(-73,-11),(-76,-15)),fill=s.coat_light,edge=None)
            shape((-75,8),((-41,29),(-6,21),(19,17)),((40,15),(64,19),(73,3)),
                  ((78,29),(46,34),(29,24)),((-3,24),(-42,32),(-65,21)),((-71,18),(-74,13),(-75,8)),fill=s.coat_shade,edge=None)
            line([(-61,-11),(-48,-3),(-47,13)],s.coat_shade,2.)
            line([(42,-18),(34,-2),(42,16)],s.coat_shade,1.8)
            # Tack follows the barrel, not the upper body.
            shape((-33,-27),((-15,-23),(12,-28),(24,-31)),((25,-11),(21,4),(21,14)),
                  ((0,21),(-18,16),(-34,10)),((-31,-5),(-35,-17),(-33,-27)),fill=s.cloth,w=1.9)
            line([(-31,6),(-9,13),(18,10)],GOLD,2.3)
            line([(15,-30),(12,-6),(10,22)],LEATHER_D,6.)
            line([(15,-28),(12,-6),(10,19)],LEATHER_L,3.)
        else:
            # The barrel recedes diagonally in the quarter view; in front
            # the hindquarters are occluded by the chest, not squeezed flat.
            rear=-67 if view=='quarter' else 0
            if view=='quarter':
                shape((-70,-16),((-74,-37),(-47,-42),(-22,-31)),((2,-26),(29,-27),(50,-18)),
                      ((69,-3),(61,27),(42,33)),((17,34),(4,23),(-19,23)),
                      ((-45,23),(-66,10),(-70,-16)),fill=s.coat,w=2.3)
                shape((-64,-18),((-56,-36),(-33,-34),(-15,-25)),((4,-21),(22,-25),(34,-17)),
                      ((20,-8),(-7,-10),(-27,-12)),((-47,-10),(-59,-11),(-64,-18)),fill=s.coat_light,edge=None)
                poly([(-37,-30),(-10,-26),(5,-21),(2,8),(-26,8),(-39,-1)],s.cloth,INK,1.8)
                line([(-37,0),(-19,7),(1,5)],GOLD,2.)
            else:
                shape((-39,-12),((-43,-40),(-21,-43),(0,-41)),((23,-43),(43,-36),(39,-12)),
                      ((43,9),(29,34),(0,35)),((-28,34),(-43,9),(-39,-12)),fill=s.coat,w=2.3)
                shape((-29,-16),((-24,-33),(-10,-35),(0,-32)),((15,-35),(28,-28),(30,-13)),
                      ((17,-18),(6,-13),(0,-5)),((-9,-15),(-23,-17),(-29,-16)),fill=s.coat_light,edge=None)
            line([(-15,14),(0,24),(16,14)],s.coat_shade,2.)


def tail(c,s,p,view,angle):
    with c.part('tail',p,key=view,degrees=angle):
        shape,poly,line,oval=local(c,p)
        if view=='front':
            shape((-4,-1),((-19,10),(-30,28),(-20,49)),((-30,40),(-34,21),(-24,7)),((-16,-4),(-8,-6),(-4,-1)),fill=s.hair)
        else:
            shape((2,-5),((-26,-10),(-36,7),(-40,26)),((-45,45),(-60,52),(-66,54)),
                  ((-45,60),(-27,46),(-23,30)),((-18,12),(-8,10),(5,5)),((8,0),(7,-4),(2,-5)),fill=s.hair)
            line([(-5,0),(-26,10),(-35,28),(-49,49)],s.hair_light,2.4)
            line([(-14,-1),(-33,11),(-40,36)],s.hair_light,1.1)


def upper_body(c,s,p,view,pitch):
    with c.part('upper_body',p,key=view,degrees=pitch):
        shape,poly,line,oval=local(c,p)
        if view=='front': l,r=-26,26
        elif view=='quarter': l,r=-25,22
        else: l,r=-20,24
        shape((l,-62),((l-9,-54),(l-6,-35),(l+1,-21)),
              ((l+5,-8),(l-5,5),(l-4,16)),((0,25),(r,21),(r+3,12)),
              ((r-1,-3),(r-4,-18),(r,-37)),((r+6,-55),(r-6,-66),(7,-68)),
              ((-4,-74),(l+3,-69),(l,-62)),fill=s.cloth,w=2.2)
        # Neckline, tunic seam and broad shoulder mantle.
        poly([(l,-58),(-9,-68),(0,-53),(10,-68),(r,-56),(14,-40),(0,-46),(-14,-41)],s.cloth_light,INK,1.4)
        poly([(-9,-68),(0,-53),(10,-68),(7,-71),(-7,-71)],s.skin,INK,1.2)
        line([(0,-51),(1,-23),(-1,4)],s.cloth_shade,1.7)
        shape((l+2,-12),((-7,-9),(9,-10),(r-3,-13)),((r-2,-7),(r-1,-3),(r,1)),
              ((9,5),(-9,4),(l+1,-1)),((l+1,-5),(l+1,-8),(l+2,-12)),fill=LEATHER,w=1.4)
        oval(4 if view!='side' else 12,-5,5,4,GOLD,LEATHER_D,1.)
        oval(4 if view!='side' else 12,-5,2.7,1.9,LEATHER,None)
        # Diagonal quiver strap and leaf-shaped clasp.
        line([(l+6,-59),(-1,-37),(r-6,-15)],LEATHER_D,6.)
        line([(l+6,-59),(-1,-37),(r-6,-15)],LEATHER_L,3.5)
        oval(-2,-37,3.4,4.4,GOLD,LEATHER_D,.9,angle=30)
        for x in (-12,11):
            if s.ornament>.5:
                line([(x-5,-45),(x,-49),(x+5,-45)],GOLD,1.3)
        line([(l+1,12),(0,17),(r,10)],s.cloth_light,1.7)


def head(c,s,p,view,pitch,hurt=False):
    with c.part('head',p,key=(view,hurt),degrees=pitch):
        shape,poly,line,oval=local(c,p)
        back=16+8*s.long_hair
        # Hair continues behind the ear and down the neck.
        shape((-21,-9),((-23,-30),(5,-34),(18,-21)),((27,-9),(17,10),(19,20)),
              ((7,17),(2,back),(-12,back)),((-8,15),(-22,19),(-26,10)),((-20,3),(-25,-3),(-21,-9)),fill=s.hair,w=1.9)
        if view=='front':
            shape((-18,-18),((-12,-28),(12,-28),(18,-18)),((23,-3),(17,13),(9,17)),
                  ((2,22),(-7,20),(-14,15)),((-23,7),(-23,-6),(-18,-18)),fill=s.skin)
            for side in (-1,1):
                poly([(side*17,-3),(side*26,-9),(side*23,5),(side*17,8)],s.skin,INK,1.4)
                line([(side*20,-2),(side*23,-4),(side*21,3)],s.skin_shade,1.)
            eyes=[(-8,-5,4.6),(8,-5,4.6)]; nose=[(-3,-2),(0,6),(5,4)]; mouth=[(-5,11),(0,12),(6,10)]
        elif view=='quarter':
            shape((-18,-19),((-9,-28),(12,-26),(19,-16)),((21,-9),(18,-4),(24,1)),
                  ((28,5),(19,7),(17,7)),((17,17),(6,21),(-5,18)),((-20,16),(-25,-5),(-18,-19)),fill=s.skin)
            poly([(-18,-6),(-28,-10),(-25,5),(-17,9)],s.skin,INK,1.4)
            line([(-21,-3),(-24,-5),(-22,3)],s.skin_shade,1.2)
            eyes=[(-3,-5,5.1),(14,-6,3.3)]; nose=[(10,-3),(13,3),(19,5)]; mouth=[(5,12),(12,13),(17,10)]
        else:
            shape((-18,-18),((-9,-26),(13,-26),(19,-16)),((21,-9),(18,-5),(23,0)),
                  ((31,5),(23,7),(20,7)),((21,16),(10,21),(-1,18)),((-15,17),(-24,-3),(-18,-18)),fill=s.skin)
            poly([(-14,-6),(-24,-11),(-23,4),(-15,9)],s.skin,INK,1.4)
            line([(-18,-3),(-21,-5),(-19,3)],s.skin_shade,1.2)
            eyes=[(10,-5,5.2)]; nose=[(18,-5),(20,2),(25,4)]; mouth=[(10,12),(16,13),(20,10)]
        oval(-4 if view=='front' else -1,5,6,4,s.skin_light,None,angle=-16)
        line(nose,s.skin_shade,1.1);line(mouth,INK,1.5)
        for x,y,rx in eyes:
            if hurt: line([(x-rx,y),(x,y+1),(x+rx,y-1)],INK,1.9)
            else:
                oval(x,y,rx,2.7,'#f4e4c8',INK,1.05)
                oval(x+min(rx-1.5,1.2 if view!='front' else .4),y,1.6,2.1,'#3f4a38',None)
            line([(x-rx,y-5),(x,y-7),(x+rx,y-5.5)],s.hair,2.6)
        # Hairline swept into the same mass as the back locks.
        shape((-20,-11),((-24,-24),(-7,-33),(8,-27)),((19,-30),(26,-22),(23,-13)),
              ((13,-18),(10,-21),(5,-19)),((-5,-12),(-12,-17),(-17,-9)),((-19,-7),(-21,-8),(-20,-11)),fill=s.hair,edge=INK,w=1.4)
        line([(-16,-23),(-6,-27),(7,-24),(15,-22)],s.hair_light,2.1)
        line([(-16,-14),(-9,-19),(1,-21)],s.hair_light,1.2)
        if s.long_hair>.5:
            line([(-18,7),(-17,16),(-11,22)],s.hair_light,1.6)
        # The brow band sits above the eyes and stays on the head.
        line([(-16,-14),(0,-17),(19,-15)],LEATHER_D,3.4)
        line([(-16,-15),(0,-18),(19,-16)],GOLD,1.3)


def quiver(c,s,p,view,pitch):
    with c.part('quiver',p,key=view,degrees=pitch):
        shape,poly,line,oval=local(c,p)
        poly([(-8,-28),(7,-30),(9,22),(-5,25)],LEATHER,INK,1.8)
        line([(-8,-27),(7,-29)],GOLD,3.)
        line([(-5,-23),(-3,20)],LEATHER_L,1.7)
        for x,y in [(-5,-39),(0,-44),(5,-38)]:
            line([(x,y),(x+2,-23)],'#b7a17b',1.5)
            poly([(x,y),(x-4,y-6),(x-1,y-11),(x+3,y-2)],s.cloth_light,INK,.9)


def bow(c,p,draw_hand,draw,angle,view,arrow):
    with c.part('bow',p,key=view,degrees=angle):
        shape,poly,line,oval=local(c,p)
        # Recurved limb, with the grip at the actor's actual solved wrist.
        pts=bezier((-12,-48),(17,-37),(14,-18),(1,0),n=16)+bezier((1,0),(14,18),(17,37),(-12,48),n=16)[1:]
        line(pts,INK,5.7);line(pts,'#9e7044',3.9);line(pts,'#d4a468',1.4)
        line([(1,-7),(1,7)],LEATHER_D,6.5)
        for y in (-5,0,5):line([(-2,y),(4,y-1)],LEATHER_L,1.3)
    # Attach the string to both bow tips and the drawing hand. Each half
    # uses a single reusable straight raster with a solved transform.
    top=add(p,rot((-12,-48),angle));bottom=add(p,rot((-12,48),angle))
    center=add(p,rot((-12,0),angle))
    notch=mix(center,draw_hand,draw)
    for name,a,b in [('bow_string_upper',top,notch),('bow_string_lower',notch,bottom)]:
        dx,dy=sub(b,a);length=math.hypot(dx,dy)
        with c.part(name,a,key='string',degrees=math.degrees(math.atan2(-dx,dy)),scale_y=length/48.):
            _,_,line,_=local(c,a)
            line([(0,0),(0,48)],'#d9c9a4',1.35)
    if arrow:
        dx,dy=sub(p,notch)
        with c.part('nocked_arrow',notch,key='arrow',degrees=math.degrees(math.atan2(dy,dx))):
            _,poly,line,_=local(c,notch)
            line([(0,0),(69,0)],'#d3b58b',1.8)
            poly([(65,-3),(75,0),(65,3)],'#bbb9a9',INK,.9)
            poly([(0,0),(5,-4),(11,0),(5,4)],s_for_arrow,INK,.75)


s_for_arrow='#638272'


def _render(s,anim,i,n,view='side'):
    t=phase(i,n,anim in ('idle','walk','run','death_idle'));p=math.tau*t
    gait=WALK if anim=='walk' else GALLOP if anim=='run' else None
    # A gathered gallop has staggered hind/fore contacts, not a diagonal trot.
    bob=0.;load=0.;release=0.;kick=0.;brace=0.;dead=0.;hurt=0.;notice=0.
    if gait: bob=(-2.8*math.cos(p) if anim=='run' else 1.1*math.cos(2*p))
    if anim=='idle':bob=1.0*math.sin(p)
    if anim=='notice':notice=track(t,[(0,0),(.45,1),(1,.8)])
    if anim in ('aim','brain_windup'):load=track(t,[(0,0),(.70,1),(1,1)])
    if anim=='shoot':
        release=track(t,[(0,0),(.22,0),(.34,1),(.54,.55),(1,0)])
        load=track(t,[(0,1),(.33,1),(.58,.7),(1,0)])
    if anim=='attack_side':
        brace=track(t,[(0,0),(.22,1),(.43,0),(1,0)])
        kick=track(t,[(0,0),(.25,0),(.39,1),(.55,.9),(.76,.25),(1,0)])
        bob=-6*brace+2*kick
    if anim=='hit':hurt=math.sin(math.pi*t)
    if anim in ('death','death_idle'):dead=track(t,[(0,0),(.32,.3),(.8,1),(1,1)]) if anim=='death' else 1.
    c=ImpScene((s.target,s),FRAME_SIZE,ORIGIN)
    c.contour = cartoon('#35292a')
    if view=='side':
        barrel=(0,-94+bob+47*dead); upper=(48,-123+bob+55*dead);tailp=(-76,-111+bob+46*dead)
        specs=[('far_hind',(-55,-93),(-68,-23),(-64,-7),False,False,.52),('far_fore',(51,-96),(62,-24),(62,-7),False,True,.12),('near_hind',(-59,-90),(-49,-14),(-56,0),True,False,.77),('near_fore',(44,-90),(37,-15),(43,0),True,True,.34)]
    elif view=='quarter':
        barrel=(-11,-91);upper=(22,-123);tailp=(-73,-108)
        specs=[('far_hind',(-48,-89),(-51,-24),(-53,-12),False,False,0),('far_fore',(43,-90),(54,-16),(55,-6),False,True,0),('near_hind',(-38,-88),(-31,-17),(-38,-5),True,False,0),('near_fore',(17,-90),(12,-16),(14,0),True,True,0)]
    else:
        barrel=(0,-94);upper=(0,-123);tailp=(15,-110)
        specs=[('far_hind',(-27,-90),(-33,-22),(-34,-9),False,False,0),('far_fore',(27,-91),(25,-20),(25,0),True,True,0),('near_hind',(27,-90),(33,-22),(34,-9),False,False,0),('near_fore',(-27,-91),(-25,-20),(-25,0),True,True,0)]
    tail(c,s,tailp,view,-10*math.sin(p)-20*dead-10*(anim=='run'))
    def leg(spec):
        name,hip,k0,f,near,fore,offset=spec
        hip=add(hip,(0,bob+47*dead))
        dx,dy=gait.foot_offset(t,offset) if gait else (0,0)
        # Rest hooves use a depth offset, not a different color.
        f=add(f,(dx+(24 if fore else -22)*dead,-9-dy))
        if near and fore:
            f=add(f,(40*kick-9*brace,-27*kick-20*brace))
        if dead: f=mix(f,(hip[0]+(34 if fore else -28),-9),dead)
        # Horse knee/hock fold in different directions. Keep lengths fixed.
        lengths=(41.5,41.5) if fore else (44,43)
        middle=None
        if view=='front':
            # Depth foreshortens the hock; it does not bend a leg sideways.
            middle=mix(hip,f,.54)
            middle=(middle[0]+(1.5 if hip[0]>0 else -1.5),middle[1])
        elif view=='quarter':
            middle=mix(hip,f,.52)
            middle=(middle[0]+(-3 if fore else 10),middle[1])
        mid,tip=limb(c,name,hip,f,lengths,(11 if fore else 17,7.0,4.8),s.coat,s.coat_light,1 if fore else -1,middle=middle)
        hoof(c,name+'_hoof',tip,view,angle=-10*dead-10*(dy>7)+(26*brace-17*kick if near and fore else 0),scale=.94)
    if view=='front':
        for spec in (specs[0],specs[2]):leg(spec)
    else:
        for spec in specs[:2]:leg(spec)
    horse(c,s,barrel,view,angle=4*dead)
    if view=='front':
        for spec in (specs[1],specs[3]):leg(spec)
    else:
        for spec in specs[2:]:leg(spec)
    pitch=(-9*load+7*release-10*brace+8*kick-12*hurt+59*dead+7*(anim=='run')) if view=='side' else 0.
    # The shoulders, neck and quiver all follow the upper body pivot.
    def T(x,y):return add(upper,rot((x,y),pitch))
    quiver(c,s,T(-22,-36),view,pitch-17)
    if view=='front':farroot=T(23,-53);nearroot=T(-23,-53)
    else:farroot=T(19,-52);nearroot=T(-19,-51)
    # Bow arm extends first; draw arm returns toward the cheek. Attach the
    # bow and hand to the solved tip, not the target before IK.
    if view=='front': far_goal=T(41,-7);near_goal=T(-36,-4)
    elif view=='quarter':far_goal=T(35,-7);near_goal=T(-30,-9)
    else:
        far_goal=T(31+40*load-7*kick,-12-31*load+4*notice+5*kick)
        near_goal=T(-27+39*load+10*kick-12*release,-8-39*load+9*release+4*notice)
    if dead:far_goal=T(44,12);near_goal=T(-36,7)
    def arm(name,root,goal,bend):
        mid,tip=limb(c,name,root,goal,(28,29),(9,6,4.7),s.skin,s.skin_light,bend)
        # Sleeve cap and bracer attach independently to the solved bones.
        a=math.degrees(math.atan2(-(mid[0]-root[0]),mid[1]-root[1]))
        with c.part(name+'_sleeve',root,key='sleeve',degrees=a):
            shape,poly,line,oval=local(c,root)
            shape((-10,-5),((-12,3),(-9,13),(-8,17)),((0,20),(6,19),(9,15)),((12,5),(9,-4),(7,-6)),((1,-9),(-5,-8),(-10,-5)),fill=s.cloth,w=1.5)
            line([(-8,13),(0,16),(8,12)],s.cloth_light,2.)
        a=math.degrees(math.atan2(-(tip[0]-mid[0]),tip[1]-mid[1]))
        with c.part(name+'_bracer',mix(mid,tip,.64),key='bracer',degrees=a):
            at=mix(mid,tip,.64);shape,poly,line,oval=local(c,at)
            poly([(-5,-6),(5,-6),(4.8,7),(-4.8,7)],LEATHER,INK,1.2)
            line([(-4,-3),(4,-3)],GOLD,1.2)
        return tip,math.degrees(math.atan2(tip[1]-mid[1],tip[0]-mid[0]))
    # Side elbows bend back; frontal elbows fold out from the chest.
    far,fa=arm('far_arm',farroot,far_goal,-1. if view=='side' else 1.)
    upper_body(c,s,upper,view,pitch)
    near,na=arm('near_arm',nearroot,near_goal,-1.)
    # The bow is slung low at rest. At full draw the string's midpoint is
    # positioned at the draw hand in the bow's local horizontal direction.
    angle=(25-12*load-9*kick+70*dead) if view=='side' else (25 if view=='quarter' else 12)
    # Use the actual draw hand's projection when aiming.
    nocked = anim in ('aim','brain_windup') or (anim=='shoot' and i<ARROW_RELEASE)
    draw=track(load,[(0,0),(.35,0),(.55,1),(1,1)]) if nocked else 0
    bow(c,far,near,draw,angle,view,nocked and load>.55)
    hand(c,'far_arm_hand',far,s.skin,s.skin_light,fa)
    hand(c,'near_arm_hand',near,s.skin,s.skin_light,na,grasp=load>.3)
    head(c,s,T(2,-83),view,pitch*.40-5*notice+12*hurt+6*dead,dead>.6 or hurt>.6)
    return finish(c,ORIGIN[1]+1,dead)


def _render_frame(anim,i,n,style=WOODLAND):
    if anim=='turnaround':
        return turn_frame(i,n,lambda:_render(style,'idle',0,8),lambda:_render(style,'idle',0,8,'front'),lambda:_render(style,'idle',0,8,'quarter'),BODY_BOX)
    return _render(style,anim,i,n)

PARENTS={'tail':'barrel','upper_body':'barrel','quiver':'upper_body','head':'upper_body','bow':'far_arm_hand','bow_string_upper':'bow','bow_string_lower':'bow','nocked_arrow':'near_arm_hand'}
for side in ('near','far'):
    for legname in ('fore','hind'):
        name=f'{side}_{legname}';PARENTS.update({name+'_upper':'barrel',name+'_lower':name+'_upper',name+'_hoof':name+'_lower'})
    name=side+'_arm';PARENTS.update({name+'_upper':'upper_body',name+'_lower':name+'_upper',name+'_sleeve':name+'_upper',name+'_bracer':name+'_lower',name+'_hand':name+'_lower'})

def render_variant(style,out_dir,**opts):
    return publish(style.target,ROWS,lambda a,i,n:_render_frame(a,i,n,style),FRAME_SIZE,BODY_BOX,actor_metadata(style),PARENTS,out_dir)

def render(out_dir,**opts):return render_variant(WOODLAND,out_dir,**opts)
