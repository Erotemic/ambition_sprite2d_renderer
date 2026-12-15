"""Mallory's detached special releases, in the existing full-frame catalog.

All four effects have different spatial language: twin-lobe compression,
a forward lance, an ascending helix, and a pair of opposing wavefronts.
Their dimensions, row clocks, origins and runtime IDs retain Smash V1's
contract. These marks do not create independent hit volumes or forces.
"""
from functools import partial
import math

from PIL import Image

from ...authoring.fx_motion import Effect, fade, particles, polar
from ._character_vfx_common import Canvas, _progress, make_spec, publish_catalog, publish_canonical, sheet_files

TARGET_NAME = 'mallory_chaos_vfx'
SHEET_FILES = sheet_files(TARGET_NAME)
FX = {'cue_family':'mallory_chaos','residency':'OwnedByCharacter','fade':'OverItsLife'}
FRAME_SIZE = (144,144)
ORIGIN = (72.,72.)
# Shadow, saturated border, hot material, nearly white core, debris.
PALETTES = {
    'malice': ((39,8,29),(142,13,46),(249,37,70),(255,239,226),(255,104,122)),
    'heart': ((92,18,39),(192,45,46),(255,177,43),(255,251,208),(255,215,111)),
}


def ribbon(e, pts, widths, pal, alpha, *, heat=.55):
    """Dark mass and bright body share geometry, with a narrower hot spine."""
    shadow,edge,body,core,_ = pal
    e.ribbon(pts,[w*2.05 for w in widths],shadow,.72*alpha)
    e.ribbon(pts,[w*1.45 for w in widths],edge,.72*alpha)
    e.ribbon(pts,widths,body,.96*alpha,core=core,core_ratio=heat)


def sample(fn, n=64):
    return [fn(i/n) for i in range(n+1)]


def tapered(n, width, p, power=.65):
    return [.07+width*(1-.72*p)*math.sin(math.pi*i/n)**power for i in range(n+1)]


def burst(e,p,pal,coherence):
    """Sensitive Dependence: colliding lobes and a compact palm flash."""
    shadow,edge,body,core,_ = pal
    a = fade(p,.13,.92)
    hot = fade(p,.0,.40)
    cx,cy = ORIGIN
    e.glow(ORIGIN,42.,body,.57*hot,aspect=.84)
    # The Lorenz-inspired double lobe visibly splits, growing more open
    # while the tails dissolve. Gold runs are more regular than red runs.
    for j in range(5):
        angle = (j-2)*.25 + .14*p*coherence
        ca,sa = math.cos(angle),math.sin(angle)
        def curve(u):
            t = math.tau*(u+.12*j+.08*p)
            r = (36+5*j)*(1+.18*p)
            x = r*math.sin(t)
            y = (.47*r+3)*math.sin(2*t)
            y += coherence*2.5*math.sin(5*t+j+5*p)
            return cx+x*ca-y*sa,cy+x*sa+y*ca
        pts = sample(curve,80)
        ribbon(e,pts,tapered(80,3.3-.37*j,p),pal,a*(1-.10*j),heat=.40)
    # The compression front is not another decorative fixed circle.
    for j in range(2):
        e.pressure_wave(ORIGIN,18+45*p+j*7,2.3-j*.65,body,.50*a*(1-.25*j),aspect=.69,phase=4*p+j)
    e.glint(ORIGIN,32*(1-.75*p),core,hot,aspect=.67,arms=4)
    # Fragmented luminous rays point away from the crossing.
    for j in range(10):
        ang = j*math.tau/10 + .16*math.sin(j*2.9)
        pts = [polar(ORIGIN,ang,8+20*p),polar(ORIGIN,ang+.08,20+26*p),polar(ORIGIN,ang,32+25*p)]
        ribbon(e,pts,[.12,2.3*(1-p),.04],pal,hot*.83)


def lunge(e,p,pal,coherence):
    """Divergence: +X leading heel, pointed rear wake; no moving projectile."""
    _,_,body,core,_ = pal
    a = fade(p,.21,.97)
    front = (114+8*p,72.)
    e.glow(front,27.,body,.48*fade(p,0,.64),aspect=.65)
    for j in range(6):
        sign = 1 if j%2 else -1
        def curve(u):
            # Each stream converges on the advancing heel. Its root moves
            # forward as the early trail dissipates; the endpoint is fixed
            # in the source-local envelope.
            x = 10+32*p+(front[0]-10-32*p)*u
            y = 72+sign*(10+4*j)*math.sin(math.pi*u)**.78
            y += coherence*5*math.sin(12*u-7*p+j)*math.sin(math.pi*u)
            y += (1-u)*sign*(5+j*2)
            return x,y
        ribbon(e,sample(curve),tapered(64,5.9-.55*j,p),pal,a*(1-.085*j),heat=.46)
    # Two curved blades break around the leading heel, not a closed glyph.
    for sign in (-1,1):
        pts=sample(lambda u:(front[0]-30*math.sin(math.pi*u),72+sign*(4+37*u)),36)
        ribbon(e,pts,tapered(36,3.8,p),pal,a*.8)
    e.glint(front,19*(1-.71*p),core,fade(p,.02,.55),angle=.04,aspect=.56)


def ascent(e,p,pal,coherence):
    """Strange Ascent: hot upward thrust, interleaved trailing ribbons."""
    _,_,body,core,_ = pal
    a = fade(p,.23,.96)
    top = 15.+3*p
    e.glow((72,top+14),30.,body,.54*fade(p,.02,.70),aspect=.85)
    # Long pointed core; the spiral trails behind the ascending hand.
    pts=sample(lambda u:(72+coherence*3*math.sin(10*u-6*p)*math.sin(math.pi*u),126-104*u))
    ribbon(e,pts,tapered(64,8.5,p),pal,.78*a,heat=.62)
    for j in range(4):
        def helix(u):
            t = u*math.tau*1.44 + j*math.tau/4 - 3*p
            radius = (38-21*u)*(1+.13*p)
            y = 127-107*u+4*math.cos(t)
            x = 72+radius*math.sin(t)+coherence*2.2*math.sin(13*u+j+6*p)
            return x,y
        ribbon(e,sample(helix,76),tapered(76,4.3-.42*j,p),pal,a*(1-.12*j),heat=.38)
    # Narrow rising shards give a clear upward direction in silhouette.
    for j in range(6):
        side=-1 if j%2 else 1
        x=72+side*(20+4*(j//2));y=105-10*j-19*p
        ribbon(e,[(x+side*7,y+23),(x,y+10),(x-side*3,y-13)], [0.05,2.2*(1-p),.05],pal,a*.8)
    e.glint((72,top+7),17*(1-.63*p),core,fade(p,.0,.52),aspect=.55)


def wave(e,p,pal,coherence):
    """Bifurcation: two distinct outward-moving low wavefronts, not a disk."""
    _,_,body,core,_ = pal
    a=fade(p,.22,.97)
    e.glow(ORIGIN,35.,body,.47*fade(p,.01,.55),aspect=.65)
    for side in (-1,1):
        # Two fronts emerge in opposite directions, leaving the center clear.
        for j in range(3):
            def front(u):
                t=(u-.5)*math.pi*.92
                x=72+side*(12+23*p+7*j+19*math.cos(t))
                y=72+(31-4*j)*math.sin(t)
                y+=coherence*1.8*math.sin(5*t+6*p+j)
                return x,y
            ribbon(e,sample(front,48),tapered(48,5.2-j*.85,p),pal,a*(1-.18*j),heat=.44)
        for j in range(3):
            sign = -1 if j%2 else 1
            def wake(u):
                start = 4+28*p
                x=72+side*(start+(60-start)*u)
                y=72+sign*(8+8*j)*u**.73
                y+=coherence*4*math.sin(12*u-5*p+j)*math.sin(math.pi*u)
                return x,y
            ribbon(e,sample(wake,48),tapered(48,3.8-j*.55,p),pal,a*.83)
        e.glint((72+side*(29+22*p),72),13*(1-.73*p),core,fade(p,0,.45),angle=.1,aspect=.7)
    e.glint(ORIGIN,23*(1-.75*p),core,fade(p,0,.39),aspect=.46)


DRAW = {'burst':burst,'lunge':lunge,'ascent':ascent,'wave':wave}


def draw(canvas,p,*,form,kind):
    if p>=1.:
        return
    pal=PALETTES[form]
    # Gold is more coherent but not a different mechanic. Both use the same
    # effect geometry, with a controlled difference in turbulence.
    e=Effect(FRAME_SIZE,scale=3)
    DRAW[kind](e,p,pal,1. if form=='malice' else .34)
    # Velocity debris leaves the attack rather than rotating as a static
    # ornament. Each particle keeps a fixed identity for the full clip.
    direction={'burst':0.,'lunge':math.pi,'ascent':math.pi/2,'wave':0.}[kind]
    spread={'burst':math.tau,'lunge':1.5,'ascent':1.6,'wave':math.tau}[kind]
    for i,part in enumerate(particles(882+len(kind),17,angle=direction,spread=spread)):
        age=max(0.,p-part.delay*.5)
        angle=part.angle
        if kind=='wave':
            angle=(0 if i%2 else math.pi)+.82*math.sin(i*2.399)
        origin={'burst':ORIGIN,'lunge':(111,72),'ascent':(72,26),'wave':ORIGIN}[kind]
        dist=8+47*age*part.speed
        at=polar(origin,angle,dist)
        if not (4<at[0]<140 and 4<at[1]<140):
            continue
        back=polar(at,angle+math.pi,5+9*(1-age)*part.speed)
        alpha=fade(p,.32,.98)*(.57+.43*part.tone)
        e.ribbon([back,at],[.06,1.35*part.size*(1-.55*age)],pal[4],alpha,core=pal[3],core_ratio=.44)
    # The catalog Canvas normally uses nearest-neighbor logical pixels.
    # Retain Effect's premultiplied antialiased finish rather than sampling
    # its supersampled lines a second time with a different filter.
    canvas.image.paste(e.finish().resize(canvas.image.size,Image.Resampling.NEAREST))


ROWS=[(f'mallory_{form}_{kind}',12,30) for form in PALETTES for kind in DRAW]
DRAWERS={f'mallory_{form}_{kind}':partial(draw,form=form,kind=kind) for form in PALETTES for kind in DRAW}
SPECS={name:make_spec('chaos','Finite chaos release in the direction of the authored strike.',relationship='release',size=136,mirror_x=('lunge' in name),orientation='facing' if 'lunge' in name else 'radial',placement='source' if ('lunge' in name or 'ascent' in name) else 'world',attachment='follow_source' if ('lunge' in name or 'ascent' in name) else 'world_locked_after_spawn') for name,_,_ in ROWS}
ORIGINS={name:ORIGIN for name,_,_ in ROWS}


def render_frame(row, i, n):
    """Render the same whole-frame art as publication for authoring review."""
    if i == n-1 and not SPECS[row]['loop']:
        return Image.new('RGBA',FRAME_SIZE)
    canvas=Canvas(FRAME_SIZE)
    DRAWERS[row](canvas,_progress(SPECS[row]['loop'],i,n))
    return canvas.finish()


def render(out_dir,**opts):
    return publish_catalog(fx=FX,target_name=TARGET_NAME,display_name='Mallory Chaos Releases',character_context_id='npc_mallory',rows=ROWS,drawers=DRAWERS,specs=SPECS,origins=ORIGINS,out_dir=out_dir,frame_size=FRAME_SIZE,whole_frames=True)


def render_canonical(out_dir,**opts):
    return publish_canonical(target_name=TARGET_NAME,rows=ROWS,drawers=DRAWERS,specs=SPECS,out_dir=out_dir,frame_size=FRAME_SIZE,crop_margin=72)
