"""Amphitheatre costumes and acting, on the historical humanoid skeleton.

Only the character-specific design and gesture choreography live here.
The common warrior rig still owns limbs, foot contacts, handgen mounting,
projection, action clocks, frame layout and runtime part publication.
"""
from __future__ import annotations

from dataclasses import replace
import math

from PIL import Image

from ...authoring.rig import smoothstep as smooth, rotate_point as rot, lerp_tuple as mix, add, sub, direction_degrees
from . import _history_humanoid_art as A
from . import _history_humanoid_rig as R
from ._history_humanoid_rig import Design, Material as M, Proportions as P, Stance as S, Gait
from ._history_warrior_designs import cartoon
from ..projectiles import shot_kit

BLACK=M('#343240','#636071','#201f2d')
CREW=M('#393944','#666477','#24242e')
PANTS=M('#484554','#686775','#282731')
WHITE=M('#eeeae3','#fffdf8','#bcb6b7')
MAKEUP=M('#f5efe8','#fffdf6','#d7c7c8')
SKIN=M('#e1ab85','#f9cba4','#b17b63')
GOLD=M('#d7a74a','#f3cd79','#aa7432')
RED=M('#c33e50','#f07174','#802b3c')
BURLAP=M('#b48c5b','#dfbc85','#80603e')
ROPE=M('#917a57','#d3bc92','#685334')
PAPER=M('#efe3c7','#fff6de','#bfb196')
INK='#302a35'


def idle(p):
    return not max(p.walk,p.notice,p.load,p.strike,p.hurt,p.fall,float(p.ranged))


def mime_stance(d,p,s):
    cyc=math.tau*p.cycle
    if idle(p):
        # Palms feel along one plane, not a wall that moves with each wrist.
        return replace(s,grip=R.add(s.grip,(0.,0.,6*math.sin(cyc))),
                       off=R.add(s.off,(0.,0.,-6*math.sin(cyc))))
    if p.walk:
        return replace(s,grip=(20.+4*math.sin(cyc),-17.,-47.),
                       off=(12.-4*math.sin(cyc),17.,-38.))
    if p.hurt:
        return replace(s,grip=(5.,-25.,-54.),off=(-8.,26.,-25.))
    if p.fall:
        return replace(s,grip=(13.,-9.,-38.),off=(-10.,23.,-10.))
    if p.load and not p.active:
        # The wall gives way into a hand-over-hand pull, before the real
        # two-palm shove.  Both gestures are inside the existing 600 ms tell.
        ms=p.elapsed*sum(d.timing)
        pull1=S((13.,-16.,-27.),(38.,17.,-37.),0.,-9.,7.,11.)
        pull2=S((39.,-16.,-38.),(10.,17.,-27.),0.,-11.,8.,12.)
        if ms<210:
            return R.blend(d.ready,d.load,smooth(ms/210))
        elif ms<320:
            return R.blend(d.load,pull1,smooth((ms-210)/110))
        elif ms<455:
            return R.blend(pull1,pull2,smooth((ms-320)/135))
        else:
            return R.blend(pull2,d.strike,smooth((ms-455)/145))
    else:
        return s


def critic_stance(d,p,s):
    if p.ranged:
        wind=S((-45.,-22.,-63.),(26.,22.,-24.),-90.,-9.,2.,9.)
        release=S((51.,-22.,-43.),(28.,21.,-23.),0.,15.,4.,10.)
        if p.load:
            return wind
        else:
            return R.blend(d.idle,release,p.strike)
    if idle(p):
        cyc=math.tau*p.cycle
        # The review is written onto the held pad, not in the air.
        return replace(s,grip=R.add(s.grip,(2.8*math.sin(3*cyc),0.,1.8*math.cos(3*cyc))))
    elif p.hurt:
        return replace(s,grip=(5.,-28.,-61.),off=(10.,28.,-37.))
    elif p.fall:
        return replace(s,grip=(8.,-9.,-61.),off=(10.,25.,-6.))
    else:
        return s


def stagehand_stance(d,p,s):
    # One hand stays wrapped around the actual rope, while the other is
    # free to cue the headset and balance the swing.
    if idle(p):
        return replace(s,angle=s.angle+4*math.sin(math.tau*p.cycle))
    if p.walk:
        return replace(s,grip=(5.,-18.,-51.),off=(5.,20.,-11.),angle=145.)
    if p.hurt:
        return replace(s,angle=81.,grip=(8.,-22.,-14.),off=(3.,25.,-51.))
    if p.fall:
        return replace(s,angle=10.,grip=(5.,-18.,-13.),off=(-9.,22.,-9.))
    # The sandbag follows through below the hand after contact. Bring the
    # hanging weight back over the shoulder without reversing the whole arc.
    if p.strike and not p.load and not p.active and p.elapsed*sum(d.timing)>=sum(d.timing[:2]):
        return replace(s,angle=500.-105.*p.strike)
    return s


DESIGNS={
    'mime': Design('mime',P(39,39,29,28,49,14,9,10.5,40,15,14,5.8,7.0,73,17),
        MAKEUP,WHITE,BLACK,BLACK,Gait(28,.62,16,'smoothstep_sine'),85,5,
        S((27,-21,-46),(27,21,-33),0.,3.,0.,5.),
        S((10,-16,-61),(10,16,-60),0.,-8.,1.,7.),
        S((34,-20,-43),(34,20,-29),0.,16.,5.,12.),
        S((66,-20,-30),(66,20,-26),0.,17.,5.,14.),
        (600,200,600),25,'none','none',(179,106,221,289),
        windup_motion=(210,145),stance_adjust=mime_stance),
    'critic': Design('critic',P(28,29,26,25,47,20,17,24,39,18,17,8.5,9.4,69,17),
        SKIN,GOLD,PANTS,BLACK,Gait(23,.74,6,'smoothstep_sine'),115,-2,
        S((23,-9,-39),(31,13,-24),-30.,-4.,0.,7.),
        S((9,-23,-39),(28,24,-28),0.,-5.,1.,9.),
        S((4,-22,-33),(-18,24,-48),0.,-10.,2.,11.),
        S((8,-22,-28),(46,23,-26),0.,15.,4.,12.),
        (250,80,350),20,'tomato','notepad',(167,133,233,289),cape=BLACK,
        windup_motion=(110,100),stance_adjust=critic_stance,ranged_release_ms=180),
    'stagehand': Design('stagehand',P(35,35,29,28,46,16,10,12,36,15,14,7.1,7.8,67,17),
        SKIN,CREW,CREW,BLACK,Gait(39,.54,13,'smoothstep_sine'),54,12,
        S((4,-18,-50),(11,19,-9),140.,3.,1.,6.),
        S((4,-18,-50),(4,19,-66),143.,-2.,0.,8.),
        S((-14,-19,-65),(5,19,-45),238.,-9.,4.,13.),
        S((40,-19,-34),(12,20,-22),395.,15.,6.,15.),
        (350,120,400),10,'sandbag','none',(174,122,226,289),
        windup_motion=(150,150),strike_arc=(10.,0.,-10.),stance_adjust=stagehand_stance),
}
DESIGNS={name:cartoon(d) for name,d in DESIGNS.items()}


def torso_outline(d,yaw,w,waist,neck,h,pts):
    if d.name!='critic':return pts
    # A rounded paunch, broader lower torso, narrow collar. The silhouette
    # changes with view; it isn't a belly circle pasted over a skinny body.
    sign,co,si=A.orientation(yaw)
    belly=w*1.13+3*co
    pts=[(-waist,5),(-w*.99,-h*.26),(-w*.94,-h*.67),(-w,-h+1),
         (-neck,-h-6),(-neck,-h-10),(neck,-h-10),(neck,-h-6),
         (w,-h+1),(w*.89,-h*.69),(belly,-h*.31),(belly*.93,-h*.06),(waist,5)]
    return [(sign*x,y) for x,y in pts]


def torso(c,d,yaw,w,waist,neck,h):
    sign,co,si=A.orientation(yaw)
    if d.name=='mime':
        for j in range(5):
            u=j/5; y=-h+5+j*(h-7)/5;rw=w+(waist-w)*u
            c.spline_polygon([(-rw+.9,y),(0,y+1.4),(rw-.9,y),
                             (rw*.94,y+4.7),(0,y+6.0),(-rw*.94,y+4.7)],BLACK.base,None,0,steps=5)
        # Two suspender straps remain visible as the chest turns.
        front=sign*.50*w*co;sep=max(2.,w*.47*si)
        for x in (front-sep,front+sep):
            A.line(c,[(x,-h+1),(x*1.08,-h*.47),(x*.80,-4)],RED.shade,4.0)
            A.line(c,[(x-.45,-h+2),(x*1.08-.45,-h*.47),(x*.80-.45,-5)],RED.light,1.5)
            c.poly([(x*.80-2,-7),(x*.80+2,-7),(x*.80+2,-3),(x*.80-2,-3)],'#bfb5a2',INK,.65)
        A.line(c,[(-neck,-h-2),(0,-h+3),(neck,-h-2)],BLACK.shade,3.0)
        c.spline_polygon([(-waist,0),(0,2),(waist,0),(waist,7),(0,9),(-waist,7)],BLACK.base,INK,1.1,steps=5)
    elif d.name=='critic':
        center=sign*w*.49*co;fw=max(5.,w*.55*si)
        # Velvet collar and tails over the white shirt and gold waistcoat.
        for side in (-1,1):
            x=center+side*fw
            A.contour(c,[(x,-h-3),(side*w*.95,-h-5),(side*w*.95,-h+11),
                       (center+side*fw*.55,-h*.44),(x,-h*.67)],BLACK,INK,1.15)
            c.poly([(x,-h-2),(side*w*.91,-h-4),(side*w*.82,-h+4),
                    (center+side*fw*.62,-h*.59)],RED.base,None)
        c.spline_polygon([(center-fw,-h+1),(center+fw,-h+1),
                         (center+fw*.65,-h*.58),(center,-h*.43),(center-fw*.61,-h*.58)],WHITE.base,INK,1.0,steps=5)
        c.poly([(center-7,-h+3),(center,-h+6),(center+7,-h+3),(center+7,-h+11),(center,-h+8),(center-7,-h+11)],BLACK.base,INK,1.)
        c.disk((center,-h+7),2.3,BLACK.light,INK,.7)
        for k in range(4):c.disk((center,-h*.48+k*6.),1.7,'#8f612d',INK,.65)
        A.line(c,[(center,-h*.45),(center+sign*2,-6),(center,3)],GOLD.shade,1.1)
        # A waistcoat pocket and watch chain over the rounded belly.
        x=center-sign*waist*.60
        A.line(c,[(x-4,-12),(x+4,-13)],GOLD.shade,2.1)
        A.line(c,[(x,-11),(center-3,-7),(center,-14)],'#fcdd85',1.25)
        A.line(c,[(-waist*.85,4),(0,7),(waist*.85,4)],GOLD.shade,2.0)
    else:
        # Black crew-neck, flat utility belt and clip-on gaffer tape.
        A.line(c,[(-neck-1,-h-2),(0,-h+3),(neck+1,-h-2)],CREW.light,2.2)
        A.line(c,[(-neck,-h),(0,-h+5),(neck,-h)],CREW.shade,1.2)
        c.spline_polygon([(-waist-1,-6),(0,-4),(waist+1,-6),(waist+1,2),(0,5),(-waist-1,2)],BLACK.shade,INK,1.2,steps=5)
        c.poly([(-4,-5),(4,-5),(4,2),(-4,2)],'#8f8b93',INK,1.)
        c.poly([(-2,-3),(2,-3),(2,0),(-2,0)],CREW.shade,None)
        x=sign*waist*.72*co+si*waist*.62
        c.oval((x,5),5.8,6.3,'#b8b2b0',INK,1.1)
        c.oval((x,5),2.8,3.2,BLACK.shade,INK,.7)
        A.line(c,[(x-4,3),(x-3,0),(x,0)],'#e4ddd5',1.1)
        A.line(c,[(-w*.7,-h*.59),(-waist*.5,-9)],CREW.light,1.)


def cape_style(d):
    return 88.,22.,RED.base


def face(c,d,yaw,expression,r,h,center):
    sign,co,si=A.orientation(yaw);m=d.skin
    def Q(x,y):return sign*x,y
    def shape(pts,mat,edge=INK,w=1.2):A.contour(c,[Q(*v) for v in pts],mat,edge,w)
    def ln(pts,col,w=1.2):A.line(c,[Q(*v) for v in pts],col,w)
    def ov(x,y,rx,ry,fill,edge=INK,w=1.,ang=0):c.oval(Q(x,y),rx,ry,fill,edge,w,ang*sign)
    # Hairlines and face markings sit on the same view-dependent head
    # contour as the warrior family. The far eye shrinks into the profile.
    if d.name=='mime':
        shape([(-r*.9,-h*.01),(-r*.93,-h*.65),(-r*.50,-h*.99),(.12*r,-h*1.04),
               (r*.74,-h*.83),(r*.82,-h*.48),(r*.20,-h*.67),(-r*.43,-h*.55),(-r*.62,h*.13)],BLACK)
        ln([(-r*.77,-h*.54),(-r*.40,-h*.82),(r*.28,-h*.85)],BLACK.light,1.5)
        ln([(-r*.42,-h*.64),(-r*.02,-h*.88),(r*.54,-h*.69)],BLACK.light,1.1)
    elif d.name=='critic':
        shape([(-r*.90,-h*.02),(-r*.86,-h*.62),(-r*.52,-h*.89),(-r*.15,-h*.90),
               (-r*.11,-h*.48),(-r*.55,-h*.29),(-r*.58,h*.24)],M('#b9b4b4','#e5dfd5','#807d87'))
    else:
        shape([(-r*.99,-h*.03),(-r*1.03,-h*.58),(-r*.73,-h*.95),(-r*.10,-h*1.10),
               (r*.62,-h*.94),(r*.94,-h*.53),(r*.93,-h*.12),(.15*r,-h*.26),(-r*.55,-h*.18)],BLACK)
        for u in (-.72,-.32,.10,.50):ln([(r*u,-h*.86),(r*u*.94,-h*.49)],CREW.light,.9)
        shape([(-r*.98,-h*.32),(0,-h*.43),(r*.93,-h*.29),(r*.93,-h*.13),(0,-h*.20),(-r*.98,-h*.11)],CREW)
    eyes=A.eye_landmarks(r,h,co,si,center,height_fraction=-.10)
    alert=expression=='alert';hurt=expression=='hurt'
    for x,y,rx in eyes:
        if hurt:ln([(x-rx,y-1),(x,y+1.5),(x+rx,y-1)],INK,1.65)
        else:
            ry=3.6 if alert else 2.4 if d.name=='mime' else 1.9 if d.name=='critic' else 2.6
            if d.name=='mime':
                ov(x,y,1.6,ry*.8,INK,None)
                ln([(x-rx,y-ry*.6),(x,y-ry),(x+rx,y-ry*.55)],INK,1.1)
            else:
                ov(x,y,rx,ry,'#fff7e8',INK,.8)
                ov(x+co*.6,y,1.3,ry*.72,INK,None)
        if d.name=='mime':ln([(x-rx,y-5),(x,y-8 if alert else y-6.8),(x+rx,y-5.2)],INK,1.8)
        else:ln([(x-rx,y-3.9),(x,y-5.2 if alert else y-3.8),(x+rx,y-4.)],BLACK.shade,1.6)
    # Nose and cheek, drawn forward of the eye line.
    nose=center+5.6*co+2.0
    if d.name=='critic':nose+=3.6*co
    shape([(center-1,-h*.08),(nose,h*.12),(nose-1,h*.25),(center-2,h*.23)],m,INK,.95)
    if d.name=='mime':
        # One anatomical tear, on the same cheek in both facings.
        # The projection exposes it progressively from the far side.
        x=R.projected_vector(R.projection(yaw),(r*.35, -r*.58,0.))[0]
        vis=1. if yaw>=90 else smooth((si-.40)/.52)
        if vis>.02:
            c.spline_polygon([(x,-h*.00),(x-2.1*vis,h*.25),(x,h*.33),(x+2.1*vis,h*.25)],BLACK.base,None,0,steps=6)
        if alert or hurt:
            ov(center+2,h*.55,3.2,4.0,'#9e2f40',INK,.95)
        else:
            ln([(center-3,h*.51),(center+1,h*.56),(center+5,h*.44)],RED.base,2.3)
    elif d.name=='critic':
        # Monocle has a fine gold rim, a highlight and a dangling chain.
        # The monocle belongs to the character's left eye (side +1).
        # On the opposite profile the far eye and chain are occluded.
        if yaw<=90 or len(eyes)>1:
            x,y,rx=eyes[0] if len(eyes)>1 and sign>0 else eyes[-1]
            vis=1. if yaw<=90 else smooth((si-.34)/.58)
            if vis>.05:
                ov(x,y,(rx+1.8)*vis,4.3*vis,'#fff3d8' if hurt else '#e1d7c7','#b38a39',1.2)
                if not hurt:ov(x+co*.5,y,1.2,1.7,INK,None)
                ln([(x+rx+1,y+3),(x+rx+4,h*.43),(x+rx*.7,h*.85)],'#b38a39',1.15)
        ov(center-3,h*.26,4.1,2.6,'#e9a091',None)
        moustache=M('#c8c5cb','#f4eee7','#8f8995')
        shape([(center-9,h*.38),(center-4,h*.29),(center,h*.40),(center+5,h*.30),
               (center+9,h*.38),(center+6,h*.56),(center,h*.48),(center-6,h*.58)],moustache,INK,.85)
        ln([(center-4,h*.65),(center+5,h*.68)],'#81594e',1.25)
        if alert or hurt:ov(center+3,h*.73,2.6,2.4,'#794941',INK,.7)
    else:
        if alert or hurt:ov(center+2,h*.53,2.4,2.5,'#734338',INK,.8)
        else:ln([(center-2,h*.53),(center+4,h*.50)],m.shade,1.3)
        # Cups on both anatomical ears; the boom and LED belong to one cup.
        for side in (-1,1):
            near=(side==1 and yaw<=90) or (side==-1 and yaw>=90)
            vis=1. if near else smooth((si-.48)/.42)
            if vis<.05:continue
            ex,ey=R.projected_vector(R.projection(yaw),(-r*.57,side*r*.83,0.))
            c.oval((ex,-h*.05),4.7*vis,6.0,'#494854',INK,1.15)
            c.oval((ex,-h*.05),2.5*vis,3.8,'#777687',None)
            if side==1:
                c.spline_line([(ex,h*.06),(ex+sign*5,h*.41),(sign*(center+4),h*.47)],BLACK.shade,2.0,steps=7)
                c.disk((sign*(center+4),h*.47),1.6,BLACK.base,INK,.65)
                c.disk((ex,-h*.19),1.25,'#ff6269',INK,.55)
        ln([(-r*.79,-h*.22),(-r*.82,-h*.67),(-r*.27,-h*.99),(.30*r,-h*.95)],'#787585',2.1)


def headgear(c,d,p,yaw,at,angle):
    if d.name!='critic':return
    q=d.proportions;sign,co,si=A.orientation(yaw);r=A.view_width(yaw,q.head_depth,q.head_width);h=q.head_height/2
    # The top hat can lift off on a hit; otherwise its pivot follows the head.
    pop=max(p.hurt,p.fall)
    offset=rot((sign*pop*9,-h*.83-pop*13),angle)
    with c.part('hat',at=add(at,offset),degrees=angle+sign*(20*pop+65*p.fall),key=('top_hat',yaw)):
        if c.cached:return
        # Crown, satin band and a shallow curved brim.
        c.oval((0,1.5),r*1.14,4.8,BLACK.shade,INK,1.3)
        A.contour(c,[(-r*.76,1),(-r*.79,-24),(-r*.53,-27),(r*.54,-27),(r*.81,-24),(r*.76,1)],BLACK)
        c.spline_polygon([(-r*.64,-23),(-r*.36,-25),(-r*.35,-5),(-r*.62,-2)],BLACK.light,None,0,steps=6)
        c.spline_polygon([(-r*.77,-7),(0,-5.5),(r*.77,-7),(r*.76,-1),(0,.5),(-r*.76,-1)],RED.base,INK,.8,steps=5)
        A.line(c,[(-r*1.02,1),(0,4),(r*1.02,1)],BLACK.light,1.3)


def far_arm_in_front(d,p,yaw,arm):
    # The mime holds both palms out in front of his chest, so at the
    # frontal part of the turn neither hand should hide behind the torso.
    shoulder,_,wrist=arm
    return (d.name=='mime' and abs(math.cos(math.radians(yaw)))<.58
            and wrist[0]>shoulder[0]+9. and p.fall<.2)


def arm_material(d,lower):
    if d.name=='mime':return d.cloth,'stripe'
    elif d.name=='critic':return BLACK,'cuff' if lower else 'plain'
    else:return CREW,'cuff' if lower else 'plain'


def pulling(p,d):
    return p.load>0 and 210<=p.elapsed*sum(d.timing)<455


def hand_options(d,p,yaw,side,far,axis):
    sign,co,si=A.orientation(yaw)
    if d.name=='mime':
        # The hand generator supplies the actual finger joints and palm.
        # Flat palms are upright on the wall; hands close around the rope.
        palms=not (p.walk or p.hurt or p.fall or pulling(p,d))
        opt={'material':WHITE,'pose_name':'flat' if palms else 'fist' if pulling(p,d) else 'open',
             'scale_factor':1.12}
        if palms:
            opt.update(angle_override=-90.,roll_override=90.-90.*si if sign>0 else -90.+90.*si)
        return False,None,opt
    elif d.name=='critic':
        opt={'material':WHITE,'scale_factor':.88}
        if side==1:
            opt['grip_radius']=1.5
            return True,None,opt
        elif p.ranged and p.load:
            opt['pose_name']='cup';return False,None,opt
        else:
            if idle(p):
                opt['grip_radius']=.85
                return True,pencil_axis(d,p),opt
            else:
                opt['pose_name']='open'
                return False,None,opt
    else:
        if side==-1:
            return True,axis,{'grip_radius':1.65}
        else:
            return False,None,{'pose_name':'open' if p.notice or p.hurt else 'relaxed'}


def pencil_axis(d,p):
    arms,_,_=R.arms_geometry(d,p)
    # Aim at a point on the pad held by the other arm. Handgen and the
    # pencil painter consume the same spatial rod direction.
    tip=R.add(arms[1][-1],(3.,0.,-15.))
    return R.norm3(R.sub(tip,arms[-1][-1]))


def gear(c,d,p,yaw,side,w,axis,far):
    sign,co,si=A.orientation(yaw)
    if d.name=='stagehand' and side==-1:
        # A rope and tied burlap weight in a single grip-aligned part. The
        # projected length changes as the same spatial swing turns to front.
        v=R.projected_vector(R.projection(yaw),axis)
        degrees=math.degrees(math.atan2(-v[0],v[1]));scale=max(.15,math.hypot(*v))
        with c.part('weapon',at=w,degrees=degrees,scale_y=scale,key='sandbag'):
            if c.cached:return
            c.line([(0,-5),(0,29)],ROPE.shade,3.4)
            c.line([(-.6,-5),(-.6,29)],ROPE.light,1.1)
            for y in range(1,28,5):c.line([(-1.2,y),(1.1,y+2)],ROPE.base,.7)
            A.contour(c,[(-3,25),(-6,31),(-15,37),(-17,54),(-11,68),(0,72),
                         (13,68),(17,55),(14,37),(6,31),(3,25)],BURLAP)
            c.spline_polygon([(-12,39),(-13,54),(-8,65),(1,66),(0,47),(-5,36)],BURLAP.light,None,0,steps=7)
            A.line(c,[(-3,32),(-6,43),(-5,49)],BURLAP.shade,1.2)
            A.line(c,[(11,40),(13,55),(6,67)],BURLAP.shade,1.6)
            A.line(c,[(-5,31),(0,33),(5,31)],ROPE.shade,3.2)
            A.line(c,[(-5,30),(0,32),(5,30)],ROPE.light,1.1)
            A.line(c,[(-16,55),(0,59),(15,55)],RED.shade,4.0)
            A.line(c,[(-15,54),(0,58),(14,54)],RED.base,2.2)
            for x in (-6,0,6):c.line([(x,69),(x+2,67)],BURLAP.shade,.85)
    elif d.name=='critic' and side==1:
        # The near hand grips the lower edge of the review pad, so it also
        # works as the close-range swatter. Keep the sheet wide in 3/4 views.
        with c.part('offhand',at=w,degrees=sign*(-12+65*p.strike*(not p.ranged)-20*p.load),key=('pad',yaw)):
            if c.cached:return
            width=12.*(.72+.28*si)
            x=sign*6*co;y=-15.
            c.poly([(x-width,y-16),(x+width,y-16),(x+width,y+16),(x-width,y+16)],BLACK.shade,INK,1.4)
            c.poly([(x-width+1,y-15),(x+width-1,y-15),(x+width-1,y+14),(x-width+1,y+14)],PAPER.base,INK,.9)
            c.poly([(x-width,y-16),(x+width,y-16),(x+width,y-11),(x-width,y-11)],RED.shade,INK,.8)
            for k in range(3):
                xx=x-width+(k+.5)*2*width/3;c.oval((xx,y-16),1.2,2.2,'#b5a89a',INK,.55)
            for k in range(4):
                yy=y-6+5*k;A.line(c,[(x-width+3,yy),(x-1,yy-.6),(x+width-3,yy+.2)],'#857969',.85)
    elif d.name=='critic' and side==-1:
        if p.ranged and p.load:
            # Use the actual projectile fruit, without its airborne trails.
            with c.part('weapon',at=add(w,(sign*3,-5)),key='tomato'):
                if not c.cached:
                    fruit=shot_kit._tomato(0,trail=False);fruit=fruit.crop(fruit.getbbox())
                    fruit.thumbnail((21*c.s,23*c.s),Image.Resampling.LANCZOS)
                    c.local.image.alpha_composite(fruit,(round(c.center[0]*c.s-fruit.width/2),round(c.center[1]*c.s-fruit.height/2)))
        elif idle(p):
            v=R.projected_vector(R.projection(yaw),pencil_axis(d,p))
            deg=math.degrees(math.atan2(-v[0],v[1]));scale=max(.10,math.hypot(*v))
            with c.part('pencil',at=w,degrees=deg,scale_y=scale,key='pencil'):
                if not c.cached:
                    c.line([(0,-8),(0,15)],'#c79a48',2.1)
                    c.line([(-.55,-8),(-.55,15)],'#f6d389',.75)
                    c.poly([(-1.,15),(1.,15),(0.,18.5)],INK,None)


def effects(c,d,p,yaw,grip,axis,arms):
    if d.name!='mime' or p.hurt or p.fall or p.walk or p.notice and not (p.load or p.strike):return
    sign,co,si=A.orientation(yaw);P=R.projection(yaw)
    wrists=[P(*arms[side][-1]) for side in (-1,1)]
    if pulling(p,d):
        # The rope is implied by the gesture and a couple of faint glints.
        # It is not a rendered physical weapon/projectile.
        x,y=wrists[0];end=(sign*(38*co+4),-3.)
        with c.part('rope_glint',at=(x,y),key=('rope_glint',yaw)):
            if not c.cached:
                for k in (0,2,4,6):
                    c.line([mix((0.,0.),end,k/8),mix((0.,0.),end,(k+1)/8)],(235,247,255,100),1.0)
    elif idle(p) or p.load or p.active:
        # A hint of the plane at the palms; never a generic notice mark.
        x=sum(w[0] for w in wrists)/2;y=min(w[1] for w in wrists)-20
        with c.part('wall_glint',at=(x+sign*3*co,y),key=('wall',yaw)):
            if not c.cached:
                c.line([(0,0),(0,12)],(238,248,255,130),1.0)
                c.line([(0,18),(0,38)],(238,248,255,95),1.0)
                c.line([(0,44),(0,54)],(238,248,255,120),1.0)


EXTRA_TRACK_PARENTS={'hat':'head','pencil':'arm_-1_hand'}
