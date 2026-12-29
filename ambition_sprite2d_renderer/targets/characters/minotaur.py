"""Minotaur family: bovine head, cloven hooves and horn-led rush."""
from __future__ import annotations
from dataclasses import dataclass, replace
import math
from ._woodland_parts import (ImpScene, INK, GOLD, GOLD_L, LEATHER, LEATHER_L, LEATHER_D,
    add, sub, mix, rot, track, phase, local, limb, hoof, hand, turn_frame, metadata, publish, finish, bone)
from ...authoring.common_draw import cartoon
from ...authoring.surface_gait import Gait

FRAME_SIZE=(360,342)
ORIGIN=(180,291)
BODY_BOX=(117,51,244,292)
ROWS=[('idle',8,110),('walk',12,90),('run',12,60),('turnaround',5,54),('notice',6,80),
      ('windup',8,65),('attack_side',18,65),('hit',6,70),('death',12,90),('death_idle',1,200)]
WALK=Gait(35,.68,9); RUN=Gait(58,.52,16)

@dataclass(frozen=True)
class MinotaurStyle:
    target:str='minotaur'
    name:str='Minotaur'
    fur:str='#986648'
    light:str='#c08b5d'
    shade:str='#704735'
    mane:str='#594033'
    mane_light:str='#865940'
    muzzle:str='#c09b7a'
    muzzle_light:str='#e1bd95'
    horn:str='#dbcca8'
    horn_light:str='#f5e6c3'
    cloth:str='#576859'
    cloth_light:str='#91a08a'
    horn_span:float=1.
    body_width:float=1.
    ornament:float=.65

BROWN=MinotaurStyle()
ASH=replace(BROWN,target='minotaur_ash',name='Ash Minotaur',fur='#777477',light='#a29d92',shade='#545258',mane='#3f3c43',mane_light='#716c72',muzzle='#b0a09a',muzzle_light='#d2c0b3',horn='#b9a887',horn_light='#eee0bd',cloth='#79534b',cloth_light='#b18a6f',horn_span=1.08,body_width=1.04,ornament=.35)
TARGET_NAME=BROWN.target

def actor_metadata(s):
    return metadata(s.target,s.name,'Biped','Heavy','minotaur_charge',['fantasy','minotaur','bovine','npc'],
        'A broad bull-headed person with a shaggy neck, sweeping horns, leather belt and cloven hooves.',
        'Braces, scrapes a hoof, lowers the horns, makes a short rush and recovers.',active=.24,recover=.84)
ACTOR_METADATA=actor_metadata(BROWN)


def torso(c,s,p,view,angle):
    with c.part('torso',p,key=view,degrees=angle):
        shape,poly,line,oval=local(c,p)
        # One contour for the shoulder girdle, chest and abdomen.
        w=s.body_width; x=37*w if view!='side' else 27*w
        shape((-x,-71),((-x-12,-63),(-x-10,-40),(-x+1,-23)),
              ((-x+8,-4),(-x+6,10),(-x+8,17)),((0,30),(x,26),(x-4,12)),
              ((x-5,-6),(x-1,-21),(x+3,-42)),((x+8,-64),(x-6,-77),(13,-80)),
              ((1,-87),(-x+8,-79),(-x,-71)),fill=s.fur,w=2.4)
        if view=='front':
            for side in (-1,1):
                shape((side*4,-65),((side*16,-74),(side*33,-65),(side*35,-52)),
                      ((side*31,-39),(side*13,-39),(side*4,-47)),((side*1,-53),(side*2,-61),(side*4,-65)),fill=s.light,edge=None)
            line([(0,-66),(0,-47),(0,-40)],s.shade,2.)
        else:
            shape((-x+4,-67),((-x+15,-76),(x-10,-73),(x-5,-58)),((x-9,-43),(9,-40),(-4,-44)),
                  ((-x+8,-46),(-x+3,-55),(-x+4,-67)),fill=s.light,edge=None)
            line([(x-7,-58),(x-15,-42),(x-9,-36)],s.shade,2.)
        if view=='side':
            # In profile the belly is his front: it follows the contour he leads with.
            shape((4,-34),((12,-37),(20,-36),(x-3,-34)),((x+2,-24),(x+1,-12),(x-4,1)),
                  ((x-12,6),(6,4),(3,-6)),((0,-16),(0,-27),(4,-34)),fill=s.light,edge=None)
            line([(5,-23),(14,-20),(x-2,-22)],s.shade,1.8)
            line([(6,-10),(14,-7),(x-3,-9)],s.shade,1.6)
        else:
            shape((-18,-29),((-10,-34),(9,-34),(18,-29)),((26,-14),(17,5),(9,7)),
                  ((-5,12),(-21,7),(-23,-7)),((-25,-16),(-23,-23),(-18,-29)),fill=s.light,edge=None)
            line([(-18,-20),(-3,-16),(14,-19)],s.shade,1.8)
            line([(-14,-8),(-2,-4),(10,-7)],s.shade,1.6)
        # Neck ruff is grown from the shoulders, not a helmet border.
        poly([(-x,-66),(-x+6,-77),(-x+14,-85),(-7,-79),(8,-85),(22,-77),(x,-65),
              (x-8,-52),(x-14,-58),(13,-44),(7,-54),(-6,-40),(-13,-52),(-25,-45),(-27,-57)],s.mane,INK,1.6)
        line([(-x+9,-65),(-18,-59),(-9,-48)],s.mane_light,1.9)
        line([(10,-70),(15,-60),(12,-51)],s.mane_light,1.7)
        # Leather harness.
        line([(-x+5,-64),(-8,-37),(19,-10)],LEATHER_D,9.)
        line([(-x+5,-64),(-8,-37),(19,-10)],LEATHER_L,5.)
        oval(-8,-37,4,4,GOLD,LEATHER_D,1.)


def kilt(c,s,p,view,angle):
    """The waist wrap: over both thighs, under the belt. It hangs, so it
    turns less than the body it is tied to."""
    w=s.body_width; x=37*w if view!='side' else 27*w
    with c.part('kilt',p,key=view,degrees=angle*.55):
        shape,poly,line,oval=local(c,p)
        back=-x-9 if view=='side' else -x-6
        front=x+7 if view=='side' else x+6
        poly([(-x+3,0),(x-3,0),(x+2,12),(front,34),(front-9,43),(front-21,38),(3,45),(-13,39),(back+10,44),(back,35),(-x-2,13)],s.cloth,INK,1.9)
        # Pleats fall from the belt; a woven band runs along the hem.
        for k in range(5):
            u=k/4; top=-x+8+(2*x-16)*u; foot=back+9+(front-back-18)*u
            line([(top,9),((top+foot)/2+1,22),(foot,34)],s.cloth_light if k%2 else INK,1.5 if k%2 else 1.1)
        line([(back+3,33),(back+11,38),(-13,34),(3,39),(front-21,33),(front-10,37),(front-3,31)],s.cloth_light,2.2)
        if s.ornament>.5:
            poly([(-5,23),(0,17),(5,23),(0,29)],GOLD,None)
    with c.part('belt',p,key=view,degrees=angle):
        shape,poly,line,oval=local(c,p)
        poly([(-x+5,-1),(x-5,-1),(x-2,10),(-x+2,10)],LEATHER,INK,1.8)
        line([(-x+6,1),(x-6,1)],LEATHER_L,1.2)
        oval(1 if view!='side' else 15,5,7,5,GOLD,LEATHER_D,1.3)
        oval(1 if view!='side' else 15,5,3.8,2.4,LEATHER,None)


def head(c,s,p,view,pitch,hurt=False):
    # Horns stay separate parts but share the skull's pose. Paint the far
    # one before the skull, and the near horn after the ear and forehead.
    def T(x,y):return add(p,rot((x,y),pitch))
    def attach_horn(name,at,side):
        # local painting uses a rotated scene only for this horn. Its raster
        # has the same local pivot in every attack pose.
        # The ordinary part placement takes local coords and degrees.
        # Keep all horn paint in the same head coordinate system.
        with c.part(name,at,key=(view,side),degrees=pitch):
            shape,poly,line,oval=local(c,at); f=s.horn_span
            def P(x,y):return (x*f*side,y)
            if view=='side':
                shape(P(0,6),(P(15,9),P(36,-6),P(38,-24)),(P(40,-34),P(34,-40),P(30,-42)),
                      (P(32,-28),P(18,-17),P(2,-12)),(P(-7,-9),P(-7,0),P(0,6)),fill=s.horn,w=2.)
                line([P(2,-6),P(17,-12),P(27,-22),P(32,-34)],s.horn_light,2.3)
                for j in (0,1,2):line([P(7+8*j,-12-5*j),P(12+7*j,1-8*j)],'#9f8e73',1.35)
            else:
                shape(P(0,8),(P(21,11),P(41,-5),P(42,-29)),(P(45,-40),P(38,-49),P(32,-53)),
                      (P(37,-33),P(24,-21),P(2,-12)),(P(-7,-8),P(-7,2),P(0,8)),fill=s.horn,w=2.)
                line([P(2,-7),P(20,-13),P(31,-26),P(37,-40)],s.horn_light,2.4)
                for j in (0,1,2):line([P(9+9*j,-14-5*j),P(14+7*j,1-9*j)],'#9f8e73',1.35)
    if view=='front':far=(-21,-22,-1); near=(21,-22,1)
    elif view=='quarter':far=(18,-25,1);near=(-22,-20,-1)
    else:far=(10,-26,-1);near=(-13,-25,-1)
    attach_horn('far_horn',T(*far[:2]),far[2])
    with c.part('head',p,key=(view,hurt),degrees=pitch):
        shape,poly,line,oval=local(c,p)
        if view=='front':
            # A broad forehead narrows into a large oval bovine muzzle.
            for side in (-1,1):
                shape((side*21,-10),((side*32,-21),(side*49,-15),(side*48,-10)),
                      ((side*43,2),(side*30,5),(side*22,2)),((side*18,-1),(side*18,-6),(side*21,-10)),fill=s.fur,w=1.6)
                line([(side*24,-6),(side*38,-10),(side*43,-10)],s.shade,2.2)
            shape((-26,-24),((-18,-37),(18,-37),(26,-24)),((34,-13),(21,5),(19,18)),
                  ((18,31),(-18,31),(-19,18)),((-21,5),(-34,-13),(-26,-24)),fill=s.fur,w=2.2)
            shape((-17,-23),((-6,-30),(7,-30),(18,-23)),((19,-11),(7,-7),(3,2)),
                  ((-1,-1),(-9,-12),(-17,-23)),fill=s.light,edge=None)
            muzzle=(0,18,21,12);eyes=[(-13,-7,5.8),(13,-7,5.8)]
            nostrils=[(-10,16),(10,16)];mouth=[(-13,24),(0,26),(13,24)]
        elif view=='quarter':
            shape((15,-15),((29,-25),(41,-20),(41,-13)),((40,-3),(28,1),(22,0)),((17,-2),(14,-8),(15,-15)),fill=s.fur,w=1.5)
            shape((-25,-24),((-11,-38),(16,-34),(24,-20)),((30,-8),(27,1),(34,10)),
                  ((40,25),(17,33),(4,29)),((-15,25),(-26,14),(-27,0)),((-31,-10),(-30,-20),(-25,-24)),fill=s.fur,w=2.2)
            shape((-19,-20),((-12,-30),(6,-32),(17,-22)),((18,-15),(7,-11),(5,-2)),
                  ((-1,-5),(-9,-15),(-19,-20)),fill=s.light,edge=None)
            shape((-24,-10),((-35,-21),(-48,-15),(-44,-8)),((-38,5),(-27,7),(-21,1)),((-20,-4),(-21,-7),(-24,-10)),fill=s.fur,w=1.6)
            line([(-27,-6),(-37,-12),(-40,-10)],s.shade,2.)
            muzzle=(16,17,21,12);eyes=[(-8,-7,6.2),(17,-9,4.1)]
            nostrils=[(10,15),(27,15)];mouth=[(3,23),(16,26),(30,23)]
        else:
            shape((-25,-22),((-12,-35),(15,-30),(23,-18)),((29,-8),(27,1),(40,8)),
                  ((51,18),(37,30),(20,28)),((2,29),(-20,18),(-23,7)),((-30,-1),(-31,-15),(-25,-22)),fill=s.fur,w=2.2)
            shape((-18,-21),((-7,-29),(12,-28),(18,-18)),((21,-9),(13,-5),(5,-3)),((-2,-10),(-10,-15),(-18,-21)),fill=s.light,edge=None)
            shape((-22,-10),((-36,-19),(-45,-13),(-42,-6)),((-37,6),(-27,7),(-20,1)),((-18,-4),(-18,-7),(-22,-10)),fill=s.fur,w=1.6)
            line([(-26,-5),(-35,-11),(-39,-9)],s.shade,2.)
            muzzle=(31,17,19,12);eyes=[(12,-7,6.6)];nostrils=[(40,15)];mouth=[(21,23),(33,25),(44,22)]
        mx,my,rx,ry=muzzle
        oval(mx,my,rx,ry,s.muzzle,INK,1.8)
        oval(mx-2,my-4,rx*.72,ry*.35,s.muzzle_light,None)
        for x,y in nostrils:oval(x,y,4,2.6,LEATHER_D,None,angle=-10)
        line(mouth,INK,1.7)
        for x,y,rx in eyes:
            if hurt:line([(x-rx,y),(x,y+2),(x+rx,y)],INK,2.2)
            else:
                poly([(x-rx,y-3),(x+rx,y-1),(x+rx-1,y+3),(x-rx+1,y+3)],'#e5bd73',INK,1.1)
                oval(x+1,y,1.9,2.6,'#433135',None)
            line([(x-rx-1,y-7),(x,y-6),(x+rx+2,y-3)],s.mane,4.)
        # Forelock connects to the shoulder ruff through the cheeks.
        poly([(-23,-23),(-20,-35),(-12,-30),(-5,-39),(4,-32),(12,-36),(22,-25),(12,-20),(7,-23),(0,-16),(-8,-24),(-18,-18)],s.mane,INK,1.5)
        line([(-15,-28),(-7,-30),(0,-24),(9,-29)],s.mane_light,2.)
        line([(-18,4),(-14,10),(-12,17)],s.shade,1.4)
    attach_horn('near_horn',T(*near[:2]),near[2])


def tail(c,s,p,view,angle):
    with c.part('tail',p,key=view,degrees=angle):
        shape,poly,line,oval=local(c,p)
        pts=[(0,0),(-18,15),(-33,34),(-39,49)]
        line(pts,INK,8.);line(pts,s.fur,5.);line(pts,s.light,1.3)
        shape((-39,43),((-42,46),(-50,58),(-45,65)),((-42,60),(-34,59),(-33,51)),((-32,47),(-37,42),(-39,43)),fill=s.mane)


def _render(s,anim,i,n,view='side'):
    t=phase(i,n,anim in ('idle','walk','run','death_idle'));cy=math.tau*t
    load=rush=notice=dead=hurt=0.;gait=WALK if anim=='walk' else RUN if anim=='run' else None
    if anim=='notice':notice=track(t,[(0,0),(.5,1),(1,.85)])
    if anim=='windup':
        load=track(t,[(0,0),(.75,1),(1,1)])
    if anim=='attack_side':
        load=track(t,[(0,0),(.31,1),(.39,1),(.48,0),(1,0)])
        rush=track(t,[(0,0),(.35,0),(.47,1),(.67,1),(.83,.28),(1,0)])
    if anim=='hit':hurt=math.sin(math.pi*t)
    if anim in ('death','death_idle'):dead=track(t,[(0,0),(.35,.35),(.86,1),(1,1)]) if anim=='death' else 1.
    bob=(1.6*math.cos(2*cy) if gait else .9*math.sin(cy)) if not (load or rush or dead) else 0.
    hip=(0,-88+bob+15*load+32*rush+54*dead)
    pitch=(7+23*load+42*rush+8*(anim=='run')-14*notice-15*hurt+72*dead) if view=='side' else 0.
    c=ImpScene((s.target,s),FRAME_SIZE,ORIGIN)
    c.contour = cartoon('#35292a')
    def T(x,y):return add(hip,rot((x,y),pitch))
    tail(c,s,T(-23,4),view,-18*load+15*rush+11*math.sin(cy)+38*dead)
    def leg(near):
        name=('near' if near else 'far')+'_leg'
        offset=0 if near else .5
        if view=='front':hx=-24 if near else 24;fx=hx*1.12;depth=0
        elif view=='quarter':hx=-17 if near else 15;fx=hx+(1 if near else 9);depth=0 if near else 8
        else:hx=-11 if near else 13;fx=-7 if near else 15;depth=0 if near else 8
        root=T(hx,9)
        dx,dy=gait.foot_offset(t,offset) if gait else (0,0)
        if load and near:
            dx-=13*load;dy+=6*load*math.sin(math.pi*t*3)**2
        dx+=((16 if near else -24)*rush)
        if rush and not near:dy+=8*rush
        fx+=dx+(44 if near else -27)*dead
        ankle=(fx,-9-depth-dy)
        hock=(fx-8*(view!='front'),ankle[1]-18)
        middle=None
        if view=='front':
            middle=mix(root,hock,.53);middle=(middle[0]+(-5 if near else 5),middle[1])
        elif view=='quarter':
            middle=mix(root,hock,.53);middle=(middle[0]+(2 if near else 6),middle[1])
        middle,tip=limb(c,name,root,hock,(33,31),(14,10,5.5),s.fur,s.light,-1 if view!='front' else (-1 if near else 1),middle=middle)
        bone(c,name+'_cannon',tip,ankle,5.6,5.,s.fur,s.light,INK,bulk=1.0)
        hoof(c,name+'_hoof',ankle,view,angle=-8*dead-12*(dy>7),scale=1.13,cloven=True)
    def arm(near):
        name=('near' if near else 'far')+'_arm'
        if view=='front':sx=-33 if near else 33; goal=T(sx*1.30,-10)
        elif view=='quarter':sx=-31 if near else 25;goal=T(sx*1.32,-11)
        else:
            sx=-23 if near else 22
            # A braced fist, then a forward shoulder/forearm drive. The
            # elbows fold out of the horn lane rather than crossing the face.
            gx=(-38 if near else 33)+(-13 if near else 12)*load+(47 if near else 19)*rush
            gy=-12-15*load-24*rush+5*notice+10*hurt
            if gait:gx+=(12 if near else -12)*math.sin(cy)
            if dead:gx+=10*dead;gy+=14*dead
            goal=T(gx,gy)
        root=T(sx,-66)
        # Side elbows bend back; frontal elbows fold out from the chest.
        bend=-1 if near or view=='side' else 1
        mid,tip=limb(c,name,root,goal,(31,34),(14,10,7.),s.fur,s.light,bend)
        # Broad cuff sits on the solved forearm, not at the wrist target.
        at=mix(mid,tip,.7); a=math.degrees(math.atan2(-(tip[0]-mid[0]),tip[1]-mid[1]))
        with c.part(name+'_cuff',at,key='cuff',degrees=a):
            shape,poly,line,oval=local(c,at)
            poly([(-8,-8),(8,-8),(7,8),(-7,8)],LEATHER,INK,1.5)
            line([(-7,-5),(7,-5)],GOLD,1.7);line([(-6,5),(6,5)],LEATHER_L,1.4)
        hand(c,name+'_hand',tip,s.fur,s.light,math.degrees(math.atan2(tip[1]-mid[1],tip[0]-mid[0])),True,1.32)
    leg(False);arm(False)
    torso(c,s,hip,view,pitch)
    leg(True);kilt(c,s,hip,view,pitch);arm(True)
    hp=T(2,-91)
    head(c,s,hp,view,(pitch+22*load+34*rush-7*notice+8*hurt-5*dead) if view=='side' else 0.,hurt>.6 or dead>.5)
    return finish(c,ORIGIN[1]+1,dead)


def _render_frame(anim,i,n,style=BROWN):
    if anim=='turnaround':
        return turn_frame(i,n,lambda:_render(style,'idle',0,8),lambda:_render(style,'idle',0,8,'front'),lambda:_render(style,'idle',0,8,'quarter'),BODY_BOX)
    return _render(style,anim,i,n)

PARENTS={'head':'torso','far_horn':'head','near_horn':'head','tail':'torso','kilt':'torso','belt':'torso'}
for side in ('near','far'):
    name=side+'_leg';PARENTS.update({name+'_upper':'torso',name+'_lower':name+'_upper',name+'_cannon':name+'_lower',name+'_hoof':name+'_cannon'})
    name=side+'_arm';PARENTS.update({name+'_upper':'torso',name+'_lower':name+'_upper',name+'_cuff':name+'_lower',name+'_hand':name+'_lower'})

def render_variant(style,out_dir,**opts):return publish(style.target,ROWS,lambda a,i,n:_render_frame(a,i,n,style),FRAME_SIZE,BODY_BOX,actor_metadata(style),PARENTS,out_dir)
def render(out_dir,**opts):return render_variant(BROWN,out_dir,**opts)
