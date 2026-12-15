"""Candidate special-mechanics art. The sim must emit each real outcome.

The loopable field/ward are persistent presentation prototypes, not one-shot
MoveEventKind::Vfx lifecycle implementations. Branch trails are local release
marks, not a preview of a simulated trajectory or damage volume.
"""
from functools import partial
import math

from PIL import Image

from ...authoring.fx_motion import Effect, fade, polar
from ...authoring.rig import smoothstep
from ..projectiles.mallory_attractor_seed import seed, FORMS
from .mallory_chaos_vfx import PALETTES, ribbon, sample
from ._character_vfx_common import Canvas, _progress, make_spec, publish_catalog, publish_canonical, sheet_files

TARGET_NAME = 'mallory_probability_vfx'
SHEET_FILES = sheet_files(TARGET_NAME)
FRAME_SIZE = (144,144)
ORIGIN = (72.,72.)
FX = {'cue_family':'mallory_probability','residency':'OwnedByCharacter','fade':'OverItsLife'}
# name, frames, ms, loop, source-local vs world, relationship
KINDS = (
    ('gather',16,50,False,'source','anticipation'),
    ('release',10,36,False,'world','release'),
    ('impact',12,38,False,'world','impact'),
    ('split',12,38,False,'world','release'),
    ('field_open',12,50,False,'world','onset'),
    ('field_loop',16,55,True,'world','sustain'),
    ('field_close',12,50,False,'world','aftermath'),
    ('ward_loop',16,45,True,'source','sustain'),
    ('redirect',12,36,False,'world','impact'),
)


def _taper(n,w):
    return [.04+w*math.sin(math.pi*i/n)**.72 for i in range(n+1)]


def _draw(e,p,form,kind):
    pal=PALETTES[form]; shadow,edge,body,core,debris=pal
    rough=1. if form=='malice' else .3
    phase=math.tau*p
    a=fade(p,.36,.97)
    if kind=='gather':
        # Finite charge-preview climb; do not use as an uninterruptible hold.
        q=smoothstep(p); r=6+13*q
        for j in range(5):
            t0=j*math.tau/5+phase
            pts=sample(lambda t:polar(ORIGIN,t0+2.8*t,(r+38)*(1-t)+r*t),48)
            ribbon(e,pts,_taper(48,2.1+1.5*q),pal,.75*fade(p,.87,1.))
        seed(e,ORIGIN,r,phase,form,wake=False,alpha=fade(p,.9,1.),orbit_count=1+int(3*q))
    elif kind in ('release','impact'):
        hot=fade(p,.04,.53)
        e.glow(ORIGIN,30+15*p,body,.65*hot)
        for j in range(3):
            r=9+43*p+4*j
            e.pressure_wave(ORIGIN,r,3-j*.6,body,a*(.65-.12*j),aspect=.75,phase=phase)
        for j in range(8):
            b=math.tau*j/8+.22*math.sin(j*2.2)
            pts=sample(lambda t:polar(ORIGIN,b+rough*.46*math.sin(math.pi*t)*(1-p),8+(20+30*p)*t),36)
            ribbon(e,pts,_taper(36,3.1*(1-.65*p)),pal,a*.78)
        e.glint(ORIGIN,32*(1-.78*p),core,hot,aspect=.61)
        if kind=='release':
            seed(e,(72+15*p,72),10*(1-.5*p),phase,form,wake=True,alpha=hot,orbit_count=2)
    elif kind=='split':
        # A parent flash at the origin and two separate outgoing traces.
        # Only runtime children are gameplay projectiles; these tails are brief.
        hot=fade(p,.03,.52)
        e.glint(ORIGIN,25*(1-.8*p),core,hot,aspect=.68)
        for s in (-1,1):
            for j in range(3):
                pts=sample(lambda t:(72+(14+46*p)*t,72+s*(9*t+28*t*t)*(0.4+.6*p)+rough*2.4*math.sin(10*t+phase+j)*math.sin(math.pi*t)),48)
                ribbon(e,pts,_taper(48,3.1-j*.72),pal,a*(.9-.18*j))
            tip=(72+14+46*p,72+s*37*(.4+.6*p))
            e.glint(tip,8*(1-.7*p),core,a,aspect=.55)
    elif kind.startswith('field_'):
        # Radially bounded, gravity-upright field. Strongest light is at the
        # perimeter: the interior intentionally stays clear for opponents.
        strength = 1. if kind=='field_loop' else (smoothstep(p) if kind=='field_open' else 1-smoothstep(p))
        r=50*(.30+.70*strength)
        e.glow(ORIGIN,r*1.18,body,.16*strength)
        for j in range(3):
            pts=sample(lambda t:polar(ORIGIN,math.tau*t+phase*(j%2*2-1),r-4*j+rough*2.4*math.sin(5*math.tau*t+phase+j)),90)
            ribbon(e,pts,[1.4+1.0*math.sin(math.tau*k/90+phase+j)**2 for k in range(91)],pal,strength*(.82-.19*j),heat=.45)
        # Branching filaments flow around the outer edge, not through it.
        for j in range(8):
            ang=j*math.tau/8+phase
            pts=sample(lambda t:polar(ORIGIN,ang+t*.85,r-3-13*math.sin(math.pi*t)),30)
            ribbon(e,pts,_taper(30,2.6),pal,.65*strength)
        for j in range(4):
            e.glint(polar(ORIGIN,j*math.tau/4+phase,r),5,core,.82*strength,aspect=.5)
    elif kind=='ward_loop':
        # Front-facing interception window: concave half shell, back open.
        for j in range(4):
            def curve(t):
                b=(t-.5)*math.pi*.94
                r=40-j*7+rough*2*math.sin(5*b+phase+j)
                return 58+r*math.cos(b),72+r*math.sin(b)
            ribbon(e,sample(curve,64),_taper(64,4.1-j*.65),pal,.9-j*.12)
        e.glow((91,72),28,body,.26)
        for j in range(3):
            y=72+26*math.sin(phase+j*math.tau/3)
            e.glint((92-abs(y-72)*.29,y),6,core,.8,aspect=.55)
    elif kind=='redirect':
        # Directional contact transient, separate from the waiting ward.
        hot=fade(p,.03,.58)
        e.glow(ORIGIN,32,body,.65*hot)
        for j in range(5):
            pts=sample(lambda t:(72+(.4+.6*p)*58*t,72+(j-2)*14*math.sin(math.pi*t)+rough*4*math.sin(9*t+phase+j)*math.sin(math.pi*t)),48)
            ribbon(e,pts,_taper(48,4.2-j*.55),pal,a)
        for j in range(2):
            e.pressure_wave(ORIGIN,8+38*p+j*6,2,body,.6*a,aspect=.66,phase=phase)
        e.glint(ORIGIN,29*(1-.8*p),core,hot,aspect=.57)
    else: raise ValueError(kind)


def draw(canvas,p,*,form,kind):
    e=Effect(FRAME_SIZE,scale=3)
    _draw(e,p,form,kind)
    canvas.image.paste(e.finish().resize(canvas.image.size,Image.Resampling.NEAREST))


ROWS=[(f'mallory_{form}_{kind}',n,ms) for form in FORMS for kind,n,ms,*_ in KINDS]
DRAWERS={f'mallory_{form}_{kind}':partial(draw,form=form,kind=kind) for form in FORMS for kind,*_ in KINDS}
SPECS={}
for form in FORMS:
    for kind,n,ms,loop,placement,relationship in KINDS:
        directional=kind in ('release','split','ward_loop','redirect')
        SPECS[f'mallory_{form}_{kind}']=make_spec('probability',kind.replace('_',' ')+'; presentation candidate, not a gameplay volume.',loop=loop,
            placement=placement,orientation='facing' if directional else 'radial',mirror_x=directional,
            attachment='follow_source' if placement=='source' else 'world_locked_after_spawn',
            size=136,relationship=relationship)
ORIGINS={row:ORIGIN for row,_,_ in ROWS}


def render_frame(row,i,n):
    if not SPECS[row]['loop'] and i==n-1:
        return Image.new('RGBA',FRAME_SIZE)
    c=Canvas(FRAME_SIZE); DRAWERS[row](c,_progress(SPECS[row]['loop'],i,n)); return c.finish()


def render(out_dir,**opts):
    return publish_catalog(fx=FX,target_name=TARGET_NAME,display_name='Mallory Probability Effects',character_context_id='npc_mallory',rows=ROWS,drawers=DRAWERS,specs=SPECS,origins=ORIGINS,out_dir=out_dir,frame_size=FRAME_SIZE,whole_frames=True)


def render_canonical(out_dir,**opts):
    return publish_canonical(target_name=TARGET_NAME,rows=ROWS,drawers=DRAWERS,specs=SPECS,out_dir=out_dir,frame_size=FRAME_SIZE,crop_margin=72)
