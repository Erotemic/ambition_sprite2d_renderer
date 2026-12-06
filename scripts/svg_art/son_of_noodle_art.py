#!/usr/bin/env python3
"""Son of Noodle: a deity whose muscle fibers are individual pasta strands.

The eight views share body landmarks, muscle construction, and costume.
SVG parts are in frame coordinates. The builder makes one rig per view.
"""
from __future__ import annotations

import math
import random
from pathlib import Path

import svgkit as S
from _cel_profile_kit import cel, along, tone

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'ambition_sprite2d_renderer/data/characters/son_of_noodle'
SIZE = (920, 780)
CX, GROUND = 460, 720
INK = '#4b2518'
PASTA = '#eeb048'
LIGHT = '#ffe1a1'
SHADOW = '#a05a23'
GOLD = '#f4c967'
CLOTH = '#a42c34'
CLOTH_DARK = '#571d2b'
CLOTH_LIGHT = '#d4544b'
IVORY = '#fff0d4'
IVORY_DARK = '#bda18a'
VIEWS = {'front': 0, 'three_quarter': 42, 'side': 90, 'back_three_quarter': 138,
         'back': 180, 'left_three_quarter': -42, 'left_side': -90,
         'left_back_three_quarter': -138}


def noodle(points, width, color=PASTA, *, highlight=True):
    """Round pasta with a toasted underside and a broad, warm light band."""
    d = S.smooth(points, closed=False, tension=.92)
    def shifted(dx,dy):
        return S.smooth([(x+width*dx,y+width*dy) for x,y in points], closed=False, tension=.92)
    pieces = [S.path(d,'none',tone(INK,.94),width+1.3),
              S.path(d,'none',tone(color,.69),width),
              S.path(shifted(-.085,-.095),'none',color,width*.79)]
    if highlight:
        pieces += [S.path(shifted(-.17,-.18),'none',tone(color,1.36),max(1.,width*.37)),
                   S.path(shifted(-.22,-.23),'none',tone(color,1.62),max(.65,width*.095))]
    return pieces


def bundle(a, b, radii, n, *, shade=1., twist=.14, bow=0., seed=0):
    """Sculpt a muscle out of curved, interleaved noodles of varied thickness.

    Each strand has its own phase, width and end position. A second layer of
    partial strands weaves over the first, instead of adding a diagonal strap.
    """
    rnd=random.Random(seed)
    point=along(a,b); length=math.dist(a,b)
    def radius(t):
        k=min(len(radii)-2,int(t*(len(radii)-1)))
        q=t*(len(radii)-1)-k
        return radii[k]*(1-q)+radii[k+1]*q
    def at(t,s): return point(t*length,s+bow*math.sin(math.pi*t))
    ts=[i/12 for i in range(13)]
    outline=[at(t,radius(t)) for t in ts]+[at(t,-radius(t)) for t in reversed(ts)]
    art=[S.path(S.smooth(outline),tone(SHADOW,shade*.83),INK,2.8)]
    diameter=2*max(radii)/n
    # The strand centers sweep across the muscle, but their endpoints remain
    # near the joint. Different phases create curved gaps and local crossings.
    order=sorted(range(n),key=lambda i:-abs(2*i/max(n-1,1)-1))
    for i in order:
        u=2*i/max(n-1,1)-1
        phase=rnd.uniform(-.65,.65)+u*1.8
        waviness=rnd.uniform(.15,.29)+twist*.7
        t0=rnd.uniform(0,.055); t1=rnd.uniform(.945,1)
        pts=[]
        for j in range(11):
            t=t0+(t1-t0)*j/10
            envelope=math.sin(math.pi*t)**.7
            cross=waviness*math.sin(math.tau*t+phase)*envelope
            s=radius(t)*(u*.76+cross*(1-.36*abs(u)))
            pts.append(at(t,s))
        width=max(4.5,diameter*rnd.uniform(.98,1.34))
        value=shade*(.91+.19*(1-abs(u))+rnd.uniform(-.09,.08))
        art+=noodle(pts,width,tone(PASTA,value))
    if max(radii)>32 and length>45:
        # Larger muscle bellies expose two curved outer fibers. They follow
        # the muscle axis and tuck into the neighboring bundle at their ends.
        for j,sg in enumerate((-1,1)):
            t0=.10+j*.22; t1=.77+j*.14
            pts=[]
            for k in range(8):
                q=k/7; t=t0+(t1-t0)*q
                s=radius(t)*sg*(.68-.83*math.sin(math.pi*q))
                pts.append(at(t,s))
            art+=noodle(pts,diameter*.81,tone(PASTA,shade*(1.07-j*.065)))
    return art


def meatball(c,r,seed,shade=1.):
    """Browned meatball with irregular toasted surface and spherical light."""
    x,y=c; rnd=random.Random(seed)
    rim=[]
    for i in range(34):
        t=math.tau*i/34; rr=r*rnd.uniform(.95,1.035)
        rim.append((x+rr*math.cos(t),y+rr*math.sin(t)))
    art = cel(S.smooth(rim),tone('#a54b23',shade),tone('#6b301c',shade),tone('#e28a47',shade),s=(7,-6),l=(3,-3))
    # Deterministic pebbled surface; vary size and value with radial lighting.
    for i in range(64):
        t=rnd.random()*math.tau; d=r*math.sqrt(rnd.random())*.86
        px,py=x+math.cos(t)*d,y+math.sin(t)*d
        rr=rnd.uniform(.075,.17)*r
        color=tone('#b96936',shade*(1.02-(px-x+py-y)/r*.15+rnd.uniform(-.16,.12)))
        art += [S.ellipse(px,py,rr,rr*.75,color,tone('#773719',shade),.85,rot=rnd.uniform(-45,45)),
                S.ellipse(px-rr*.25,py-rr*.3,rr*.38,rr*.17,tone(color,1.25))]
    return art


def eye(c,r,aim,*,back=False,shade=1.,angry=False,inner=1):
    x,y=c; art=meatball(c,r,19 if aim>=0 else 43,shade)
    if back:
        return art
    ex=x+aim*r*.30; ey=y+r*.045; er=r*.70
    # The inner corner is lower than the outer corner. In wrath, the brow
    # presses further down without changing the eye's pivot or meatball size.
    slope=.24 if angry else .12
    lower=.02 if angry else -.38
    upper_l=(ex-er*.92,ey+er*(lower-inner*slope))
    upper_r=(ex+er*.92,ey+er*(lower+inner*slope))
    opening=[upper_l,(ex-er*.40,ey+er*(lower-inner*slope*.45-.10)),
             (ex+er*.40,ey+er*(lower+inner*slope*.45-.10)),upper_r,
             (ex+er*.73,ey+er*.53),(ex,ey+er*.91),(ex-er*.73,ey+er*.53)]
    sil=S.smooth(opening,tension=.58)
    ix=ex+aim*er*.20; iy=ey+er*.28
    iris=[S.ellipse(ix,iy,er*.46,er*.57,'#ae5e20','#6e3219',1.4),
          S.ellipse(ix,iy,er*.24,er*.40,'#251a15'),
          S.ellipse(ix-er*.14,iy-er*.18,er*.13,er*.14,'#fff8df')]
    art+=cel(sil,IVORY,'#d4af80','#fffaf0',iris,s=(2,-2),l=(1,-1),width=2.1)
    # Raised, toasted eyelid lip provides a readable expression at game scale.
    art+=[S.line([upper_l,(ex,ey+er*(lower-.12)),upper_r],tone('#753319',shade),3.6),
          S.line([(upper_l[0]+3,upper_l[1]-2),(ex,ey+er*(lower-.23)),(upper_r[0]-3,upper_r[1]-2)],tone('#c57739',shade),1.5)]
    return art


def hand(wrist,heading,scale,open_hand=False,shade=1.,thumb=1):
    """A noodle palm, with four knuckles and an opposing thumb."""
    P=along(wrist,(wrist[0]+math.cos(heading),wrist[1]+math.sin(heading)))
    def p(t,s): return P(t*scale,s*scale)
    art=bundle(p(-8,0),p(28,0),[17*scale,24*scale,23*scale,16*scale],5,shade=shade,twist=.18,seed=12)
    for i in range(4):
        s=-19+i*12.4
        if open_hand:
            length=[41,49,47,36][i]
            pts=[p(16,s),p(28,s*1.14),p(length,s*1.25),p(length+7,s*1.18)]
        else:
            pts=[p(14,s),p(31,s*1.02),p(41,s*.96),p(41,s*.62),p(30,s*.48)]
        art+=noodle(pts,12.3*scale,tone(PASTA,shade*(.99+i*.016)))
    ts=thumb*1.
    pts=([p(1,15*ts),p(9,29*ts),p(24,34*ts),p(31,29*ts)] if open_hand else
         [p(4,16*ts),p(18,26*ts),p(29,19*ts),p(30,6*ts)])
    art+=noodle(pts,16*scale,tone(PASTA,shade*1.04))
    return art


def foot(ankle,forward,scale,shade):
    x,y=ankle; dx=forward*scale
    # Five individual noodle toes over a broad, grounded heel.
    end=(x+dx,y+17)
    art=bundle((x,y-9),end,[17*scale,27*scale,25*scale,19*scale],5,shade=shade,seed=5)
    for i in range(5):
        s=(i-2)*8.4*scale
        art+=noodle([(x+s*.72,y+8),(x+s+dx*.6,y+20),(x+s+dx,y+23-abs(i-2)*1.1)],
                    (13-abs(i-2))*scale,tone(PASTA,shade*(1.02-i*.015)))
    return art


def medallion(x,y,r):
    art=[S.ellipse(x,y,r+2,r+2,'#75421e',INK,2.4),
         S.ellipse(x-1,y-1,r,r,GOLD,INK,1.5),S.ellipse(x-1,y-1,r*.79,r*.79,'#a55e28','#fff1b3',2)]
    # Bowl and rising steam: the same divine emblem on all views.
    art += [S.path(S.smooth([(x-r*.52,y-r*.05),(x+r*.52,y-r*.05),(x+r*.34,y+r*.28),(x,y+r*.43),(x-r*.35,y+r*.27)], tension=.55),GOLD),
            S.line([(x-r*.59,y-r*.11),(x+r*.59,y-r*.11)],IVORY,2.4)]
    for k in (-1,0,1):
        art.append(S.line([(x+k*r*.23,y-r*.22),(x+k*r*.23-r*.06,y-r*.34),(x+k*r*.23+r*.05,y-r*.48),(x+k*r*.23,y-r*.61)],GOLD,2.1))
    for sign in (-1,1):
        for k in range(5):
            a=.18+k*.23
            art.append(S.ellipse(x+sign*r*(.58*math.cos(a)+.04),y+r*(.16+.49*math.sin(a)),r*.12,r*.045,GOLD,rot=sign*(60-k*13)))
    return art


def meander(a,b,depth=6,spacing=14):
    """A repeating right-angle border following a cloth hem."""
    length=math.dist(a,b)
    if length<10:return []
    q=along(a,b); n=max(1,int(length/spacing)); unit=length/n
    pts=[]
    for i in range(n):
        t=i*unit
        pts.extend([q(t,0),q(t+unit*.62,0),q(t+unit*.62,depth),
                    q(t+unit*.25,depth),q(t+unit*.25,depth*.5),
                    q(t+unit*.85,depth*.5),q(t+unit*.85,0),q(t+unit,0)])
    return pts


def cloth(sil,base,shade,light,folds,trim=None):
    items=[]
    for pts,c,w in folds:
        # Taper each fold to its ends; draw a fabric plane instead of a stripe.
        lhs=[]; rhs=[]
        for i,(x,y) in enumerate(pts):
            a=pts[max(0,i-1)]; b=pts[min(len(pts)-1,i+1)]
            dx,dy=b[0]-a[0],b[1]-a[1]; length=math.hypot(dx,dy) or 1
            r=w*.65*(.25+.75*math.sin(math.pi*i/max(1,len(pts)-1)))
            lhs.append((x-dy/length*r,y+dx/length*r)); rhs.append((x+dy/length*r,y-dx/length*r))
        items.append(S.path(S.smooth(lhs+rhs[::-1],tension=.75),c))
    if trim:
        items += [S.line(trim,GOLD,7),S.line(trim,tone(base,.7),1.5)]
        # Use an interior offset toward the garment's top. The silhouette
        # clips the meander, including corners of a curved hem.
        border=[(x,y-10) for x,y in trim]
        for a,b in zip(border,border[1:]):
            pts=meander(a,b,5,16)
            if pts:
                items.append(S.path(S.smooth(pts,closed=False,tension=0),'none',GOLD if base!=IVORY else '#aa4436',2.4))
    return cel(S.smooth(sil,tension=.72),base,shade,light,items,s=(8,-7),l=(4,-3),width=2.6)


def layout(yaw):
    """Project anatomical landmarks. Positive yaw faces screen right."""
    a=math.radians(yaw); co,si=math.cos(a),math.sin(a)
    rear=co<-.25
    def p(x,y,z=0): return (CX+x*co+z*si,y)
    # Joint landmarks. The side view keeps the arms and feet on distinct planes.
    joints={'pelvis':p(0,453),'torso':p(0,440),'head':p(0,214,28),
            'halo':p(0,157,0),'skirt_left':p(-24,439,22),'skirt_right':p(24,439,22),
            'cape':p(0,271,-27), 'radiance':p(0,168,0)}
    parents={'pelvis':None,'torso':'pelvis','head':'torso','halo':'head',
             'skirt_left':'pelvis','skirt_right':'pelvis','cape':'torso','radiance':'halo'}
    dims={}
    for name,sg in [('right',-1),('left',1)]:
        near=-sg*si
        # Move the front leg/hand forward slightly in profile.
        sh=p(sg*148,264,0)
        el=p(sg*184,357,10+sg*28*abs(si))
        wr=p(sg*185,443,22+sg*42*abs(si))
        hip=p(sg*60,453,0)
        knee=p(sg*78,574,14+sg*34*abs(si))
        ankle=p(sg*86,680,9+sg*44*abs(si))
        for suffix,xy,parent in [('arm_u',sh,'torso'),('arm_l',el,name+'_arm_u'),('hand',wr,name+'_arm_l'),
                                 ('leg_u',hip,'pelvis'),('leg_l',knee,name+'_leg_u'),('foot',ankle,name+'_leg_l')]:
            joints[name+'_'+suffix]=xy; parents[name+'_'+suffix]=parent
        stalk_base=p(sg*23,200,31)
        stalk_tip=p(sg*55,125-(8 if near<0 else 0),37+sg*14*abs(si))
        joints[name+'_stalk']=stalk_base; parents[name+'_stalk']='head'
        joints[name+'_eye']=stalk_tip; parents[name+'_eye']=name+'_stalk'
        joints[name+'_tendril']=p(sg*34,212,9); parents[name+'_tendril']='head'
        joints[name+'_aureole']=p(sg*95,190,-16); parents[name+'_aureole']='torso'
        dims[name]=(sg,near,1+.11*near)
    return joints,parents,dims,p,rear,co,si


def make_view(view):
    yaw=VIEWS[view]; J,parents,dims,p,rear,co,si=layout(yaw)
    S.configure(dx=0,dy=0,ink=INK,ow=1.25,colors={})
    records=[]
    def part(name,bone,z,art,channel=None,default=0):
        pid=name.replace('_','-'); records.append((pid,name,bone,z,channel,default))
        S.part(pid,name.replace('_',' ').title(),name,bone,z,art)
    # Permanent halo plus a separate, animated radiance layer. The aura is
    # transparent outside the glyphs; it never fills the gameplay silhouette.
    x,y=J['halo']; rx=118+22*abs(co); ry=103
    halo=[S.ellipse(x,y,rx,ry,'none','#763c17',8),S.ellipse(x,y,rx,ry,'none','#e5a030',5.8),
          S.ellipse(x,y,rx,ry,'none','#fff3b6',2.1),S.ellipse(x,y,rx-10,ry-9,'none','#bd7929',1.7)]
    for i in range(24):
        a=math.tau*i/24; ux,uy=math.cos(a),math.sin(a)
        base=(x+(rx+3)*ux,y+(ry+3)*uy)
        tip=(x+(rx+(19 if i%2==0 else 10))*ux,y+(ry+(19 if i%2==0 else 10))*uy)
        halo.append(S.path(S.poly([tip,(base[0]-uy*3,base[1]+ux*3),(x+(rx-4)*ux,y+(ry-4)*uy),(base[0]+uy*3,base[1]-ux*3)]),GOLD,INK,.75))
    part('halo','halo',0,halo)
    x,y=J['radiance']; glow=[]
    # Open arcs and pointed rays rather than a solid luminous disk.
    for i in range(4):
        pts=[(x+(rx+22)*math.cos(a),y+(ry+16)*math.sin(a)) for a in [i*math.pi/2+.13+k*1.30/14 for k in range(15)]]
        glow += [S.path(S.smooth(pts,closed=False),'none','#e3a02a',11,extra=' opacity="0.20"'),
                 S.line(pts,'#ffdb74',2.8),S.line(pts,'#fff4cd',1.1)]
    for i in range(16):
        a=math.tau*i/16+.13; ux,uy=math.cos(a),math.sin(a)
        r1=rx+26; r2=rx+(62 if i%4==0 else 39)
        t=(x+r2*ux,y+(ry+(25 if i%4==0 else 17))*uy)
        m=(x+r1*ux,y+(ry+14)*uy)
        glow.append(S.path(S.poly([t,(m[0]-uy*3,m[1]+ux*3),(x+(rx+12)*ux,y+(ry+7)*uy),(m[0]+uy*3,m[1]-ux*3)]),'#ffda6e',extra=' opacity="0.85"'))
    part('radiance','radiance',-2,glow,'divine_radiance',.0)
    # Cape hangs from the shoulders, not the legs. Visible behind the body.
    cx=J['torso'][0]; w=86+48*abs(co); drift=-42*si
    cape=[(cx-w*.82,264),(cx+w*.78,270),(cx+w*.85,342),(cx+w*1.17+drift,472),
          (cx+w*.90+drift,552),(cx+w*.25+drift,530),(cx+drift-8,569),(cx-w*.58+drift,547),
          (cx-w*1.16+drift,569),(cx-w-18,418)]
    folds=[]
    for u in (-.75,-.32,.14,.58):
        folds.append(([(cx+w*u,282),(cx+w*u*.88+drift*.3,370),(cx+w*u*1.15+drift*.8,479),(cx+w*u*1.2+drift,538)],'#4e1928',13+abs(u)*6))
        folds.append(([(cx+w*u+7,287),(cx+w*u*.9+drift*.3+9,371),(cx+w*u*1.15+drift*.8+10,479),(cx+w*u*1.2+drift+8,535)],'#a83b42',5))
    part('cape','cape',49 if rear else 3,cloth(cape,'#81242f','#421724','#c34448',folds,cape[4:9]))
    # Leg and arm masses. The taper follows the joint axis, so strands overlap
    # the hinge rather than opening a crack when it rotates.
    for name,(sg,near,k) in dims.items():
        # In front/back views both sides have the same depth; in quarter views
        # the closer assembly draws last. The costume never follows a leg.
        far=near<-.02; z=7 if far else 20; shad=.82 if far else 1.
        a,b,c=(J[name+'_'+s] for s in ('leg_u','leg_l','foot'))
        part(name+'_leg_u',name+'_leg_u',z,bundle(a,b,[33*k,54*k,50*k,35*k,27*k],7,shade=shad,bow=sg*4,seed=1))
        part(name+'_leg_l',name+'_leg_l',z+1,bundle(b,c,[25*k,43*k,37*k,24*k,20*k],6,shade=shad,bow=-sg*5,seed=7))
        part(name+'_foot',name+'_foot',z+2,foot(c,si*30,k*1.15,shad))
        sh,el,wr=(J[name+'_'+s] for s in ('arm_u','arm_l','hand'))
        az=5 if far else 52
        part(name+'_arm_u',name+'_arm_u',az,bundle(sh,el,[35*k,54*k,49*k,35*k,26*k],7,shade=shad,bow=sg*6,seed=3))
        part(name+'_arm_l',name+'_arm_l',az+1,bundle(el,wr,[28*k,44*k,40*k,28*k,24*k],6,shade=shad,bow=-sg*3,seed=8))
        heading=math.atan2(wr[1]-el[1],wr[0]-el[0])
        part(name+'_hand',name+'_hand',az+2,hand(wr,heading,k*1.14,False,shad,sg),'grip_'+name,1)
        part(name+'_hand_open',name+'_hand',az+3,hand(wr,heading,k*1.14,True,shad,sg),'open_'+name,0)
        # A cast effect follows the wrist. The small incomplete rings frame
        # the palm; their opacity is controlled by the move, not the eye pose.
        fx=along(wr,(wr[0]+math.cos(heading),wr[1]+math.sin(heading)))
        cx,cy=fx(43*k,0); rad=38*k
        aura=[]
        for j in range(3):
            pts=[(cx+rad*math.cos(a),cy+rad*math.sin(a)) for a in
                 [heading+j*math.tau/3+.13+i*.14 for i in range(12)]]
            aura += [S.path(S.smooth(pts,closed=False),'none','#e9a32d',9,extra=' opacity="0.22"'),
                     S.line(pts,'#ffcf68',3.5),S.line(pts,'#fff1bd',1.25)]
        for j in range(4):
            a=heading+j*math.pi/2+.47; ux,uy=math.cos(a),math.sin(a)
            x,y=cx+(rad+6)*ux,cy+(rad+6)*uy
            aura.append(S.path(S.poly([(x+ux*9,y+uy*9),(x-uy*2.5,y+ux*2.5),
                        (x-ux*6,y-uy*6),(x+uy*2.5,y-ux*2.5)]),'#fff0b0'))
        part(name+'_cast_radiance',name+'_hand',az-1,aura,'cast_'+name,0)
    # Pelvis and V-shaped torso: sculpt separate pecs, abs, traps and obliques.
    w=math.hypot(150*co,83*si); waist=math.hypot(78*co,56*si)
    x=CX; face_x=x+si*30
    torso_sil=[(x-w*.78,244),(x-w,282),(x-w*.85,337),(x-waist,426),(x-waist*.78,460),(x+waist*.78,460),(x+waist,426),(x+w*.85,337),(x+w,282),(x+w*.78,244),(x,232)]
    art=cel(S.smooth(torso_sil),'#b97832','#79421f',PASTA,s=(8,-6),l=(3,-2))
    # Deeper fibers support the visible pectorals and obliques, so gaps
    # between the sculpted muscle groups never become plain brown panels.
    for sg in (-1,1):
        for i in range(5):
            f=i/4
            pts=[(x+sg*w*(.34+.12*f),263),
                 (x+sg*w*(.59+.20*f),302+f*18),
                 (x+sg*(waist*.42+w*.21*f),354+f*16),
                 (x+sg*waist*(.30+.55*f),421)]
            art+=noodle(pts,13+f*4,tone(PASTA,.73+.15*f))
    # Obliques and side bands, then the big pectoral/back muscle fans.
    for sg in (-1,1):
        a=(x+sg*w*.75,316); b=(x+sg*waist*.72,436)
        art+=bundle(a,b,[22,30,27,20,12],5,shade=.85,twist=.12,bow=sg*7,seed=sg+7)
    center=face_x if not rear else x-si*24
    if abs(co)<.3:
        center=x+si*36
    # Pectoral bundles fan out from a sternum, not vertically like the arms.
    for sg in (-1,1):
        outer=x+sg*w*.79; inner=center+sg*7
        if abs(outer-inner)<20: outer=inner+sg*20
        a=(outer,266 if not rear else 254); b=(inner,323 if not rear else 367)
        spread=math.dist(a,b)
        art+=bundle(a,b,[25, min(49,spread*.48),min(44,spread*.46),30,18],7,shade=.94 if sg*si>0 else 1.,twist=.09,bow=-19 if sg<0 else 19,seed=sg+16)
    if not rear:
        for j in range(3):
            y=352+j*28; r=20-j*2.1; half=waist*(.62-j*.095)
            for sg in (-1,1):
                a=(center+sg*8,y-7); b=(center+sg*half,y+5)
                art+=bundle(a,b,[r*.67,r,r*.9,r*.5],4,shade=1.-j*.055,twist=.065,seed=j+30)
    else:
        # Back muscles run down the spine and flare toward the shoulder blades.
        for sg in (-1,1):
            art+=bundle((center+sg*15,279),(center+sg*18,423),[14,24,25,20,11],5,shade=.94,twist=.08,bow=sg*7,seed=21)
    part('torso','torso',30,art)
    # Meatballs nest among the upper shoulder strands, tying the body back to
    # the original FSM's material rather than reading as metal armor.
    for name,(sg,near,k) in dims.items():
        sh=J[name+'_arm_u']
        c=(sh[0]-sg*co*28,sh[1]-24)
        part(name+'_shoulder_meatball','torso',29 if near<-.02 else 51,
             meatball(c,22*k,73+(sg+1)*9,.89 if near<-.02 else 1.))
    # Deltoids on the shoulder sockets overlap the chest and upper arm.
    for name,(sg,near,k) in dims.items():
        sh=J[name+'_arm_u']; el=J[name+'_arm_l']; v=along(sh,el)
        a=v(-12,0); b=v(34,0)
        part(name+'_deltoid',name+'_arm_u',31 if near<-.02 else 55,
             bundle(a,b,[27*k,46*k,40*k,25*k],7,shade=.86 if near<-.02 else 1.,twist=.12,seed=41))
    # Pelvic core connects both thigh roots beneath the waist sash.
    pelvic= S.smooth([(x-waist*.88,420),(x-waist*.94,463),(x-waist*.48,495),(x,507),
                      (x+waist*.48,495),(x+waist*.94,463),(x+waist*.88,420)])
    part('pelvis','pelvis',18,cel(pelvic,'#c17b33',SHADOW,'#e4aa51',s=(8,-6),l=(3,-2)))
    # Waist sash and split robe. Front opening and independent swinging panels.
    belt=[(x-waist-5,416),(x-waist*.8,405),(x+waist*.75,416),(x+waist+7,434),(x+waist*.7,458),(x-waist*.84,450)]
    part('waist_sash','pelvis',40,cloth(belt,CLOTH,CLOTH_DARK,CLOTH_LIGHT,[
        ([(x-waist,421),(x,436),(x+waist,437)],'#742330',5),
        ([(x-waist*.8,433),(x,445),(x+waist*.65,449)],'#e46e56',2)]))
    for name,sg in [('skirt_left',-1),('skirt_right',1)]:
        a=(x+sg*12,434); b=(x+sg*(waist+7),439); out=(x+sg*(waist+12),525+12*(sg*si)); end=(x+sg*24,565-10*(sg*si))
        # Side hems keep the central thigh gap free. Cloth is hip-mounted.
        sil=[a,b,(b[0]+sg*7,465),out,(end[0]+sg*12,end[1]+3),end,(a[0]+sg*4,475)]
        base=IVORY if (sg<0 and not rear) else CLOTH
        dark=IVORY_DARK if base==IVORY else CLOTH_DARK
        light='#fffaf1' if base==IVORY else CLOTH_LIGHT
        art=cloth(sil,base,dark,light,[([(a[0]+sg*10,433),(a[0]+sg*16,475),(end[0]+sg*5,end[1]-10)],dark,8),
                                       ([(b[0]-sg*9,439),(b[0]+sg*2,478),(out[0]-sg*7,out[1]-6)],light,4)],
                  [out,(end[0]+sg*12,end[1]+3),end])
        part(name,name,42 if not rear else 46,art)
    # One asymmetric ivory drape over the anatomical left shoulder. Reverse
    # projection changes its screen position, not the shoulder it occupies.
    sh=J['left_arm_u']; sx=sh[0]; dest=p(-49,433,22 if not rear else -24)
    sw=28+9*abs(co)
    drape=[(sx-16,242),(sx+17,244),(sx+23,267),((sx+dest[0])*.5+19,344),(dest[0]+24,427),
           (dest[0]+6,447),(dest[0]-21,448),(dest[0]-35,422),((sx+dest[0])*.5-24,339),(sx-27,265)]
    part('shoulder_drape','torso',48,cloth(drape,IVORY,IVORY_DARK,'#fffaf0',[
        ([(sx+2,271),((sx+dest[0])*.5+1,346),(dest[0]+4,423)],'#c4a891',13),
        ([(sx-8,278),((sx+dest[0])*.5-11,350),(dest[0]-10,418)],'#fffaf2',7),
        ([(sx-16,270),((sx+dest[0])*.5-17,345),(dest[0]-23,416)],'#d4b69a',4)],
        [(sx+13,269),((sx+dest[0])*.5+13,358),(dest[0]+18,426)]))
    if not rear:
        part('brooch','torso',57,medallion(sx+3,263,20))
        mx=x+25*si
        part('medallion','pelvis',58,medallion(mx,442,30))
    else:
        # The front clasps are on the far surface, not duplicated on the back.
        part('brooch','torso',38,[S.ellipse(sx+3,263,11,6,'#af7530',INK,1.5)])
        part('medallion','pelvis',38,[S.line([(x-20,442),(x+20,442)],CLOTH_DARK,3)])
    # Curl the free strands in unequal arcs. They should look alive even at
    # rest, not like four parallel pipes emerging from each shoulder.
    hx,hy=J['head']; hr=math.hypot(51*co,42*si)
    for name,(sg,near,k) in dims.items():
        ox,oy=J[name+'_tendril']; sign=sg*(1 if co>=0 else -1)
        if abs(co)<.3: sign=-1 if near>0 else 1
        art=[]
        for i,(reach,rise,fall) in enumerate(((95,66,6),(131,30,28),(105,5,46),(74,47,58))):
            off=8*i
            pts=[(ox,oy+off*.4),(hx+sign*(hr+18),hy-rise*.50+off*.4),
                 (hx+sign*(hr+reach*.64),hy-rise),(hx+sign*(hr+reach),hy-rise+22),
                 (hx+sign*(hr+reach*(.81+.06*(i%2))),hy+fall*.40),(hx+sign*(hr+reach*(.58+.11*(i%3))),hy+fall)]
            art+=noodle(pts,8.5+i*.7,tone(PASTA,.84 if near<0 else 1.02))
        part(name+'_tendril',name+'_tendril',12,art)
        # These smaller unbound strands lift out of the body during divine
        # exertion. A separate bone gives each a lagging, weightless motion.
        ax,ay=J[name+'_aureole']; sign=sg*(1 if co>=0 else -1)
        if abs(co)<.3: sign=-1 if near>0 else 1
        arc=noodle([(ax+sign*71,ay-41),(ax+sign*99,ay-63),(ax+sign*132,ay-52),
                    (ax+sign*139,ay-29),(ax+sign*121,ay-17)],7.5,tone(PASTA,1.08))
        part(name+'_aureole',name+'_aureole',10,arc,'floating_noodles',0)
    # Two meatball eyes on separate flexible stalks. No duplicate face eyes.
    for name,(sg,near,k) in dims.items():
        a=J[name+'_stalk']; b=J[name+'_eye']; bend=(b[0]-a[0])*.45
        art=noodle([a,(a[0]+bend,a[1]-28),(b[0]-bend*.15,b[1]+22),b],15*k,tone(PASTA,.87 if near<0 else 1.04))
        part(name+'_stalk',name+'_stalk',32 if near<0 else 60,art)
        part(name+'_eye',name+'_eye',61 if near<0 else 64,eye(b,24*k,si,back=rear,shade=.87 if near<0 else 1.,inner=1 if b[0]<hx else -1),'eye_normal',1)
        part(name+'_eye_angry',name+'_eye',62 if near<0 else 65,eye(b,24*k,si,back=rear,shade=.87 if near<0 else 1.,angry=True,inner=1 if b[0]<hx else -1),'eye_angry',0)
    # A compact crown of intertwined pasta, with a readable open mouth
    # between the hanging strands. Only the stalks carry eyes.
    art=[]
    for i in range(7):
        u=(i-3)/3
        art+=noodle([(hx+u*hr*.50,hy-32),(hx+u*hr*.98,hy-19),(hx+u*hr*.91,hy+3),
                     (hx+u*hr*.69+5*math.sin(i),hy+26),(hx+u*hr*.47+6*math.sin(i+1),hy+40)],
                    12+(1-abs(u))*4,tone(PASTA,.90+.12*(1-abs(u))))
    if rear:
        # The nape has a continuous fall of long, crossing noodles; it is not
        # a second copy of the front facial knot.
        for i in range(6):
            u=(i-2.5)/2.5
            art+=noodle([(hx+u*hr*.66,hy-24),(hx+u*hr*.75-11*math.sin(i),hy-2),
                         (hx+u*hr*.44+8*math.sin(i),hy+23),(hx+u*hr*.55,hy+52)],14,tone(PASTA,.94+i*.023))
    else:
        # Dark oral recess gives the expressive mouth a stable foundation.
        mx=hx+si*9; my=hy+9
        # The mouth is the only dark opening; no separate face mask.
        for i in range(3):
            u=(i-1)*10
            art+=noodle([(mx+u,hy+15),(mx+u*.85,hy+31),(mx+u*1.2,hy+44),(mx+u*.9,hy+53)],10.5,tone(PASTA,.96+i*.04))
    part('head','head',62,art)
    if not rear:
        closed=[S.path(S.smooth([(mx-21,my+3),(mx-9,my-2),(mx+9,my-2),(mx+21,my+3),(mx+8,my+5),(mx-8,my+5)],tension=.60),'#48221a',INK,1.4),
                S.line([(mx-13,my+9),(mx,my+7),(mx+13,my+9)],'#b87a34',2.3)]
        roar=[S.path(S.smooth([(mx-25,my-9),(mx,my-15),(mx+25,my-9),(mx+21,my+21),(mx,my+42),(mx-21,my+21)]),'#3a1b19',INK,2.2),
              S.ellipse(mx,my+25,15,8,'#b85443'),
              S.path(S.smooth([(mx-20,my-7),(mx,my-12),(mx+20,my-7),(mx+14,my+1),(mx-14,my+1)],tension=.4),IVORY)]
        part('mouth','head',63,closed,'mouth_closed',1)
        part('mouth_roar','head',63,roar,'mouth_open',0)
        # Sculpt the moustache outward away from the mouth. Cheek strands
        # frame the opening and never paint over its center.
        art=[]
        for sg in (-1,1):
            for i in range(3):
                art+=noodle([(mx+sg*(7+i*7),hy-22+i*2),(mx+sg*(22+i*8),hy-14+i*7),
                             (mx+sg*(33+i*6),hy+6+i*6),(mx+sg*(29+i*7),hy+25+i*7),
                             (mx+sg*(18+i*10),hy+42+i*5)],11.5-i*.6,tone(PASTA,1.09-i*.045))
            art+=noodle([(mx+sg*2,hy-23),(mx+sg*19,hy-30),(mx+sg*36,hy-27),(mx+sg*45,hy-18)],13,tone(PASTA,1.12))
        part('face_tendrils','head',66,art)
    text=S.document(size=SIZE,design='Son of Noodle',layer_id='son-of-noodle-'+view,label=view,
                    comment=['<!-- Generated by scripts/svg_art/son_of_noodle_art.py. -->'],joints=S.joints_layer(J))
    # The SVG editor should show one expression / hand shape at a time. The
    # renderer explicitly selects each layer through the rig's opacity channels.
    for pid,name,bone,z,channel,default in records:
        if channel and not default:
            text=text.replace(f'id="{pid}" inkscape:',f'id="{pid}" style="display:none" data-rig-editor-visibility="editor-only" inkscape:',1)
    return text,J,parents,records


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    for view in VIEWS:
        (OUT/f'{view}.svg').write_text(make_view(view)[0],encoding='utf8')


if __name__=='__main__':
    main()
