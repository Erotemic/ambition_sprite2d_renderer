"""Hand-local mathematical construction and Max Power pressure art.

Fixed center anchor; no attack boxes or target placement decisions. The two
Max Power rows are also usable as transient sprite-rig overlay art. Held
pressure is a loop; the cast, impact and transformation releases are finite.
"""
from pathlib import Path
import math
from PIL import Image
from ...authoring.fx_motion import Effect, Billow, fade, polar, sparks
from ...authoring.sheet_build import build_sheet, write_canonical
from . import _oiler_fx_parts as fx
from . import _oiler_combat_finish as mat

TARGET_NAME='oiler_cast_vfx'
FRAME_SIZE=(128,128)
ORIGIN=(64.,64.)
ROWS=[('euler_trace',14,36),('pressure_gather',16,45),('governor_gather',16,45),
      ('cog_impact',10,40),('max_power_compression',10,42),('max_power_release',12,55)]
LOOPS={'pressure_gather','governor_gather'}
FX={'cue_family':'oiler_cast','residency':'OwnedByCharacter','fade':'OverItsLife'}


def trace_angle(p):
    return -math.pi*fx.between(0.,.7,p)


def trace(e,p):
    # A unit vector rotates in the complex plane. The drawn arc is a partial
    # construction, with perpendicular projection and one bright solving point.
    o=ORIGIN;r=26.; a=fade(p,.76,1.)
    theta=trace_angle(p)
    e.glow(o,33,mat.AMBER,.13*a)
    e.line([(34,64),(94,64)],mat.COOL,.8,.53*a)
    e.line([(64,34),(64,94)],mat.COOL,.8,.53*a)
    e.arc(o,r,0,math.tau,.8,fx.BRASS_DARK,.56*a)
    for j in range(12):
        ang=j*math.tau/12
        e.line([polar(o,ang,r-1.7),polar(o,ang,r+1.7+(j%3==0)*1.8)],fx.BRASS_HI,.8,.7*a)
    pts=[polar(o,theta*k/48,r) for k in range(49)]
    mat.luminous(e,pts,[.18+1.55*(k/48)**.7 for k in range(49)],a)
    tip=pts[-1]
    e.line([o,tip],fx.BRASS_HI,1.4,a)
    e.line([tip,(tip[0],o[1])],mat.COOL,.8,a*.8)
    e.glint(tip,5.8,mat.HOT,a,angle=theta)


def pressure(e,p,governor=False):
    o=ORIGIN;theta=p*math.tau
    e.glow(o,19,mat.AMBER,.23)
    # Gauge ring, angular ticks and needle; hot steam compresses inwards
    # rather than exploding during the held state.
    r=18. if governor else 15.
    e.arc(o,r,-math.pi*.86,math.pi*1.72,1.35,fx.BRASS_DARK,.94,core=fx.BRASS_HI)
    for j in range(9):
        a=-math.pi*.86+j*math.pi*1.72/8
        e.line([polar(o,a,r-3),polar(o,a,r+1)],fx.BRASS_HI,.9,.85)
    if governor:
        for j in range(3):
            a=theta+j*math.tau/3
            e.line([o,polar(o,a,13)],fx.STEEL,1.2,.86)
            fx.disc(e,polar(o,a,13),3.5,fx.BRASS,.96,grow=.6)
        fx.cog(e,o,6.,theta,teeth=8)
    else:
        # The needle rocks near a loaded state; actual fill belongs to runtime.
        a=.52+.12*math.sin(theta)
        e.line([o,polar(o,a,r-5)],mat.HOT,1.5,.94)
        fx.disc(e,o,2.1,fx.BRASS,.95,grow=.7)
        for j in range(5):
            age=(p+j/5)%1.;a=j*math.tau/5+.18*math.sin(theta)
            center=polar(o,a,23-9*age)
            e.glow(center,5+1.2*age,(202,223,226),.26*math.sin(math.pi*age))
            e.arc(center,3.5,a-.8,1.9,1.15,(231,241,237),.7*math.sin(math.pi*age))
    e.glint(polar(o,-2.2,r),4.,mat.HOT,.52+.2*math.sin(theta),angle=.25)


def compression(e,p):
    o=ORIGIN;a=fx.between(0.,.20,p)*fade(p,.82,1.)
    r=fx.lerp(43.,21.,fx.between(0.,.9,p))
    for j in range(6):
        th=j*math.tau/6+p*.85
        pts=[polar(o,th+.95*t,r+(1-t)*8,.78) for t in (0.,.25,.5,.75,1.)]
        mat.luminous(e,pts,[.08,1.3,2.1,1.1,.05],a)
    for j in range(2):
        e.pressure_wave(o,r+j*5,1.2,mat.COOL,.54*a,aspect=.76,phase=p*4)
    e.glow(o,20,mat.AMBER,.17*a)


def release(e,p):
    # Keep the torso center mostly transparent. Steam escapes from two flanks,
    # the pressure front grows outward and the metal sparks follow momentum.
    o=ORIGIN;q=fx.ease_out(p);a=fade(p,.18,.88)
    r=15+43*q
    for j in range(2):
        e.pressure_wave(o,r-5*j,2.9-1.3*p,mat.COOL,a*(.8-.27*j),aspect=.72,phase=p*7)
        e.arc(o,r-5*j,0,math.tau,1.05,mat.AMBER,a*.65,aspect=.72,core=mat.HOT)
    for sign in (-1,1):
        bs=[]
        for j in range(7):
            t=j/6.;x=64+sign*(14+31*q*t);y=64-5-24*q*t-7*p
            bs.append(Billow((x,y),4+9*t,5+11*t,.9))
        # Use the shared volume painter, not white opaque rings over the face.
        fx.steam(e,bs,phase=p*8,opacity=.57*fade(p,.35,.95),palette=fx.STEAM,detail=1.6)
        sparks(e,(64+sign*15,64),p,seed=35+sign,count=8,speed=50,angle=0 if sign>0 else math.pi,
            spread=1.5,gravity=21,colors=(fx.BRASS_HI,mat.HOT),alpha=a,length=10)
    if p<.25:
        for sign in (-1,1): e.glint((64+sign*(14+13*q),64),9*(1-p*3),mat.HOT,fade(p,0,.23),aspect=.66)


def render_frame(row,i,n):
    if row not in LOOPS and i==n-1:return Image.new('RGBA',FRAME_SIZE)
    p=i/max(1,n if row in LOOPS else n-1)
    e=Effect(FRAME_SIZE,scale=3)
    if row=='euler_trace': trace(e,p)
    elif row=='pressure_gather': pressure(e,p)
    elif row=='governor_gather': pressure(e,p,True)
    elif row=='cog_impact': mat.radial_release(e,ORIGIN,p,25,seed=58,energy=.95)
    elif row=='max_power_compression': compression(e,p)
    elif row=='max_power_release': release(e,p)
    else: raise ValueError(row)
    return e.finish()


ACTOR_METADATA={'actor':{'character_id':'fx_'+TARGET_NAME,'display_name':'Oiler Casting and Pressure VFX'},
    'body':{'body_plan':'Effect','body_kind':'Overlay','mass_class':'Light','locomotion_hint':'Stationary','traits':['fx','oiler']},
    'sockets':{'origin':{'source':TARGET_NAME+'.geometry','point':{'x':64.,'y':64.}}},'tags':['fx','oiler']}


def render(out_dir,**opts):
    out=Path(out_dir);out.mkdir(parents=True,exist_ok=True)
    products=build_sheet(target=TARGET_NAME,fx=FX,rows=ROWS,render_fn=render_frame,out_dir=out,
        frame_size=FRAME_SIZE,auto_crop=False,trim=False,actor_metadata=ACTOR_METADATA,
        row_looping={r:r in LOOPS for r,_,_ in ROWS})
    return [Path(products[k]) for k in ('spritesheet','yaml','ron','actor','canonical','canonical_transparent','preview') if products.get(k)]


def render_canonical(out_dir,**opts):
    return write_canonical(TARGET_NAME,ROWS,render_frame,Path(out_dir),frame_size=FRAME_SIZE,auto_crop=False)
