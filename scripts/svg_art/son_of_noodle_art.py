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
INK = '#402419'
PASTA = '#efb34f'
LIGHT = '#ffe1a1'
SHADOW = '#a65a24'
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
    """A rounded, shaded strand, not a line drawn on a solid muscle."""
    d = S.smooth(points, closed=False, tension=.88)
    pieces = [S.path(d, 'none', INK, width + 1.55),
              S.path(d, 'none', tone(color, .72), width),
              S.path(S.smooth([(x-width*.085,y-width*.10) for x,y in points], closed=False, tension=.88),
                     'none', color, width*.85)]
    if highlight:
        pieces.append(S.line([(x-width*.20,y-width*.20) for x,y in points],
                             tone(color, 1.52), max(1.,width*.22), tension=.88))
    return pieces


def bundle(a, b, radii, n, *, shade=1., twist=.14, bow=0., seed=0):
    """Taper a muscle along its axis; braid several continuous curved strands.

    The core only closes gaps between strands. The outer contours and highlights
    belong to the strands themselves. Radius samples locate the muscle belly.
    """
    rnd = random.Random(seed)
    point = along(a,b)
    length = math.dist(a,b)
    ts = [i/(len(radii)-1) for i in range(len(radii))]
    def at(t,s):
        return point(t*length,s+bow*math.sin(math.pi*t))
    outline = [at(t,r) for t,r in zip(ts,radii)] + [at(t,-r) for t,r in reversed(list(zip(ts,radii)))]
    art = [S.path(S.smooth(outline), tone(SHADOW,shade), INK, 2.6)]
    # Lay the shadow-side fibers first. Strands curve into the tendon at both ends.
    for i in range(n):
        u = 2*i/max(n-1,1)-1
        wobble = rnd.uniform(-.04,.04)
        pts = []
        for k,(t,r) in enumerate(zip(ts,radii)):
            s = r*(u*.77 + (twist*2+wobble)*math.sin(math.tau*t+u*1.65)*math.sin(math.pi*t))
            pts.append(at(t,s))
        width = max(5., 2*max(radii)/n*1.25)*rnd.uniform(.87,1.15)
        color = tone(PASTA, shade*(.89+.22*(1-abs(u))+rnd.uniform(-.055,.055)))
        art += noodle(pts,width,color)
    # A loose strand wraps across the muscle, instead of every fiber being parallel.
    if max(radii)>32:
        for j in range(1 if seed%2 else 2):
            t0=.25+j*.38+(seed%3)*.025
            rr=max(radii)*.75
            pts=[at(t0-.08,-rr*.67),at(t0,-rr*.22),at(t0+.065,rr*.34),at(t0+.13,rr*.61)]
            art+=noodle(pts,width*.70,tone(PASTA,shade*1.04))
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
    ex=x+aim*r*.34; ey=y+r*.045; er=r*.66
    art += [S.ellipse(ex,ey,er*.93,er,IVORY,INK,2.1),
            S.ellipse(ex+aim*er*.26,ey+er*.05,er*.49,er*.56,'#b36c27',INK,1.1),
            S.ellipse(ex+aim*er*.28,ey+er*.05,er*.28,er*.38,'#23171a'),
            S.ellipse(ex+aim*er*.28-er*.12,ey-er*.13,er*.115,er*.12,'#ffffff')]
    # Outer corners rise and inner corners fall: a determined expression.
    # The wrath pose makes this slant more pronounced.
    drop=.22 if angry else -.18
    rim=[(ex-er*.91,ey-er*.27+inner*(-er*.22)),(ex-er*.53,ey-er*.88),
         (ex+er*.53,ey-er*.88),(ex+er*.91,ey-er*.27+inner*(er*.22)),
         (ex+er*.48,ey-er*.16+drop*er+inner*er*.13),
         (ex-er*.48,ey-er*.16+drop*er-inner*er*.13)]
    art.append(S.path(S.smooth(rim,tension=.55),tone('#ad572a',shade),INK,1.8))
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
    items=[S.line(p, c, w) for p,c,w in folds]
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
            'cape':p(0,271,-27)}
    parents={'pelvis':None,'torso':'pelvis','head':'torso','halo':'head',
             'skirt_left':'pelvis','skirt_right':'pelvis','cape':'torso'}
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
        dims[name]=(sg,near,1+.11*near)
    return joints,parents,dims,p,rear,co,si


def make_view(view):
    yaw=VIEWS[view]; J,parents,dims,p,rear,co,si=layout(yaw)
    S.configure(dx=0,dy=0,ink=INK,ow=1.25,colors={})
    records=[]
    def part(name,bone,z,art,channel=None,default=0):
        pid=name.replace('_','-'); records.append((pid,name,bone,z,channel,default))
        S.part(pid,name.replace('_',' ').title(),name,bone,z,art)
    # A ring is actual divine regalia, isolated from the head and limbs.
    x,y=J['halo']; rx=118+22*abs(co); ry=105
    halo=[S.ellipse(x,y,rx,ry,'none','#8b4e21',7),S.ellipse(x,y,rx,ry,'none','#f9b841',4.8),
          S.ellipse(x,y,rx,ry,'none','#fff1b3',1.8),S.ellipse(x,y,rx-9,ry-8,'none','#db9030',2)]
    for i in range(12):
        a=math.tau*i/12; ux,uy=math.cos(a),math.sin(a)
        tip=(x+(rx+17)*ux,y+(ry+17)*uy); base=(x+(rx+4)*ux,y+(ry+4)*uy)
        halo.append(S.path(S.poly([tip,(base[0]-uy*4,base[1]+ux*4), (x+rx*ux,y+ry*uy),(base[0]+uy*4,base[1]-ux*4)]),GOLD,INK,1.0))
    part('halo','halo',0,halo)
    # Cape hangs from the shoulders, not the legs. Visible behind the body.
    cx=J['torso'][0]; w=80+45*abs(co); drift=-37*si
    cape=[(cx-w,276),(cx+w*.75,273),(cx+w+drift,432),(cx+w*.82+drift,532),(cx+drift-10,508),(cx-w+drift-38,548),(cx-w-18,422)]
    part('cape','cape',36 if rear else 3,cloth(cape,CLOTH_DARK,'#351823','#7d2937',[
        ([(cx-w*.55,302),(cx-w*.65,410),(cx-w*.8+drift,514)],'#7e2937',8),
        ([(cx+w*.28,304),(cx+w*.16,436),(cx+w*.15+drift,505)],'#3e1724',12)],cape[3:6]))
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
    # Pelvis and V-shaped torso: sculpt separate pecs, abs, traps and obliques.
    w=math.hypot(150*co,83*si); waist=math.hypot(78*co,56*si)
    x=CX; face_x=x+si*30
    torso_sil=[(x-w*.78,244),(x-w,282),(x-w*.85,337),(x-waist,426),(x-waist*.78,460),(x+waist*.78,460),(x+waist,426),(x+w*.85,337),(x+w,282),(x+w*.78,244),(x,232)]
    art=cel(S.smooth(torso_sil),SHADOW,'#67351d',PASTA,s=(8,-6),l=(3,-2))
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
    drape=[(sx-15,244),(sx+15,244),(sx+18,269),((sx+dest[0])*.5+16,350),(dest[0]+22,435),
           (dest[0]-16,450),(dest[0]-33,424),((sx+dest[0])*.5-19,334),(sx-23,266)]
    part('shoulder_drape','torso',48,cloth(drape,IVORY,IVORY_DARK,'#fffaf0',[
        ([(sx+2,271),((sx+dest[0])*.5+1,346),(dest[0]+4,423)],'#c4a891',8),
        ([(sx-8,278),((sx+dest[0])*.5-11,350),(dest[0]-10,418)],'#fffaf2',4)],
        [(sx+13,269),((sx+dest[0])*.5+13,358),(dest[0]+18,426)]))
    if not rear:
        part('brooch','torso',57,medallion(sx+3,263,20))
        mx=x+25*si
        part('medallion','pelvis',58,medallion(mx,442,30))
    else:
        # The front clasps are on the far surface, not duplicated on the back.
        part('brooch','torso',57,[S.ellipse(sx+3,263,11,6,'#af7530',INK,1.5)])
        part('medallion','pelvis',58,[S.line([(x-20,442),(x+20,442)],CLOTH_DARK,3)])
    # Hair-like trailing tendrils, independently articulated from head and eyes.
    hx,hy=J['head']; hr=math.hypot(51*co,42*si)
    for name,(sg,near,k) in dims.items():
        ox,oy=J[name+'_tendril']; sign=sg*(1 if co>=0 else -1)
        if abs(co)<.3: sign=-1 if near>0 else 1
        art=[]
        for i in range(4):
            art+=noodle([(ox,oy+8+i*8),(hx+sign*(hr+16+i*11),hy-27+i*10),
                         (hx+sign*(hr+46+i*10),hy-43+i*17),(hx+sign*(hr+64+i*9),hy-36+i*17),
                         (hx+sign*(hr+67+i*11),hy-16+i*16),(hx+sign*(hr+54+i*10),hy-10+i*16)],8+i*.6,tone(PASTA,.85 if near<0 else 1.03))
        part(name+'_tendril',name+'_tendril',12,art)
    # Two meatball eyes on separate flexible stalks. No duplicate face eyes.
    for name,(sg,near,k) in dims.items():
        a=J[name+'_stalk']; b=J[name+'_eye']; bend=(b[0]-a[0])*.45
        art=noodle([a,(a[0]+bend,a[1]-28),(b[0]-bend*.15,b[1]+22),b],15*k,tone(PASTA,.87 if near<0 else 1.04))
        part(name+'_stalk',name+'_stalk',32 if near<0 else 60,art)
        part(name+'_eye',name+'_eye',61 if near<0 else 64,eye(b,24*k,si,back=rear,shade=.87 if near<0 else 1.,inner=1 if b[0]<hx else -1),'eye_normal',1)
        part(name+'_eye_angry',name+'_eye',62 if near<0 else 65,eye(b,24*k,si,back=rear,shade=.87 if near<0 else 1.,angry=True,inner=1 if b[0]<hx else -1),'eye_angry',0)
    # A small, majestic noodle head rather than a human face painted gold.
    art=[]
    for i in range(9):
        u=(i-4)/4; x0=hx+u*hr*.5
        art+=noodle([(x0,hy-28),(hx+u*hr*.98,hy-13),(hx+u*hr*.96,hy+8),
                     (hx+u*hr*.70+9*math.sin(i),hy+24),(hx+u*hr*.52+8*math.sin(i+1),hy+36+13*(1-abs(u)))],12+(1-abs(u))*4,tone(PASTA,.94+.14*(1-abs(u))))
    for sg in (-1,1):
        art+=noodle([(hx+sg*3,hy-20),(hx+sg*hr*.43,hy-32),
                     (hx+sg*hr*.80,hy-21),(hx+sg*hr*.55,hy-8)],12,tone(PASTA,1.12))
    part('head','head',62,art)
    if not rear:
        # Mouth lives among the lower strands. Separate closed and roar shapes.
        mx=hx+si*8; my=hy+6
        closed=[S.path(S.smooth([(mx-19,my+1),(mx,my+4),(mx+19,my+1),(mx,my+8)],tension=.55),'#51271e')]
        roar=[S.path(S.smooth([(mx-22,my-3),(mx,my-12),(mx+22,my-3),(mx+16,my+27),(mx,my+39),(mx-17,my+26)]),'#3a1b19',INK,2.2),
              S.ellipse(mx,my+25,12,8,'#b85443'),
              S.path(S.smooth([(mx-17,my-2),(mx,my-8),(mx+17,my-2),(mx+13,my+3),(mx-13,my+3)],tension=.4),IVORY)]
        part('mouth','head',63,closed,'mouth_closed',1)
        part('mouth_roar','head',63,roar,'mouth_open',0)
        # Flowing moustache/beard noodles overlap the mouth corners.
        art=[]
        for sg in (-1,1):
            for i in range(3):
                art+=noodle([(mx+sg*(5+i*8),hy-12-i*2),(mx+sg*(20+i*8),hy+3),
                             (mx+sg*(33+i*7),hy+18),(mx+sg*(20+i*7),hy+38+i*3)],10.5,tone(PASTA,1.04+i*.025))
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
