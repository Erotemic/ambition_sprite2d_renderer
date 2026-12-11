"""Original Girdle face recipes on native CharGen head tracks.

The front, three-quarter and profile painters are the production recipes,
executed by the vector backend rather than redrawn. Rear cels are authored
separately. All expressions use native channels, not raster sprites.
"""
from __future__ import annotations
from dataclasses import dataclass
from ...chargen import face
from ...chargen.drawkit import Part
from ...chargen.svgout import SvgFragment, mix
from ...chargen.legacy_vector import VectorKit
from ...targets.characters import girdle as legacy
from ...targets.characters._round_looks import girdle as legacy_round

INK='#251a30'

@dataclass(frozen=True)
class Drawing:
    outline: str
    hair: str
    shade: str
    comb: tuple[str,...]
    ears: tuple[tuple[float,float,float,float,int],...]
    anchor: float=0.

# No legacy rear-facing hand-painted cel: retain the R3 rear artwork.
BACK=Drawing(
    'M-9.1 -5.8 C-9.3 -10.4 -5.5 -13 0 -13 C5.5 -13 9.3 -10.4 9.1 -5.8 L7.8 3.7 C7 8.9 4.4 11.7 0 11.7 C-4.4 11.7 -7 8.9 -7.8 3.7 Z',
    'M-12 -15 H12 V4.8 L5.8 7.2 L1 8.5 L-4.8 7.5 L-8.3 5.3 H-12 Z','M-12 5.9 H12 V13 H-12 Z',
    ('M-4.4 -11 Q-7 -2.4 -4.4 5.1','M-.7 -11.6 Q-2.8 -3.2 -.9 6.3','M3 -11 Q4 -3.4 2.7 5.8'),
    ((-8.1,.8,1.8,2.9,-1),(8.1,.8,1.8,2.9,1)))
BACK_3Q=Drawing(
    'M-8.7 -5.8 C-9 -10.8 -5.7 -13 -.4 -13 C4.7 -13 8.7 -9.8 8.8 -4.2 L8 3.8 C7.2 8.5 5.2 11.9 1 11.9 C-3.3 11.9 -5.2 8.7 -6.4 5 C-8.2 2.6 -9 -1.4 -8.7 -5.8 Z',
    'M-12 -15 H12 V-6.8 L7.2 -3.5 L6.7 .5 L5.2 3 L4 7.1 L-.7 8.4 L-5.4 7 L-8 4.9 H-12 Z','M-10 4.5 Q1 10 9 5 L9 13 H-10 Z',
    ('M3.8 -10.7 Q-3.4 -12 -7 -6','M5.8 -8.9 Q-1.4 -9.8 -5.9 -3.1','M2.2 -5.8 Q-3 -4.5 -4.9 2'),
    ((6.4,1.,1.95,3.,1),),-.45)
DRAWINGS=dict(back_3q=BACK_3Q,back=BACK)


def path(d,fill='none',stroke='none',width=0.):
    return f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width:.3f}" stroke-linecap="round" stroke-linejoin="round"/>' if d else ''


def oval(x,y,rx,ry,fill,stroke='none',width=0.):
    return f'<ellipse cx="{x:.3f}" cy="{y:.3f}" rx="{rx:.3f}" ry="{ry:.3f}" fill="{fill}" stroke="{stroke}" stroke-width="{width:.3f}"/>'


def design_scale(fig):
    return fig.hh/25.4


def eyewear_contact(fig):
    """Approximate 3D outer-rim landmark from front and profile cels."""
    x,y,z=fig.joints['neck'];s=design_scale(fig)
    return x-6.25*s,y-11.6*s,z+8.4*s


def _rear_parts(ctx,parts,joints):
    d=DRAWINGS[ctx.view.key]
    s=design_scale(ctx.fig)*ctx.cv.unit
    x,y=ctx.cv.xy(joints['neck'])
    flip=-1 if ctx.view.mirrored and ctx.view.key in ('front','back') else 1
    tf=f'translate({x:.6f} {y:.6f}) scale({s*flip:.8f} {s:.8f}) translate({d.anchor} -11.0)'
    skin,hair=ctx.skin,ctx.hair
    shadow=mix(skin,'#a07062',.33);deep='#a07062';comb=mix(hair,'#a59398',.46)
    out=[p for p in parts if p.bone!='head' or p.name=='neck_upper']
    def add(name,z,xml,channel=None,default=None):
        if xml:out.append(Part(name,'head',z,[SvgFragment(xml,tf)],name.replace('_',' '),channel,default))
    clip=f'girdle-{ctx.view.key}-head-silhouette'
    base=f'<defs><clipPath id="{clip}">{path(d.outline,"white")}</clipPath></defs>'
    base+=path(d.outline,INK,INK,2.55)+path(d.outline,skin)
    base+=f'<g clip-path="url(#{clip})">'+path(d.shade,shadow)+path(d.hair,hair)
    for line in d.comb:base+=path(line,stroke=comb,width=.54)
    base+='</g>'
    for ex,ey,rx,ry,side in d.ears:
        base+=oval(ex,ey,rx,ry,skin,INK,1.25 if ctx.view.key in ('front','back') else .82)
        base+=path(f'M{ex+.3*side} {ey-1.55} Q{ex-1.*side} {ey-.35} {ex-.3*side} {ey+.35} L{ex+.42*side} {ey+1.65}',stroke=deep,width=.53)
    add('head',50,base)
    return out


def _eye_mode(e):
    if e.lid>.75 or e.squint>.65:
        return 'closed'
    if e.lid<-.32:
        return 'wide'
    if e.gaze[1]>.20:
        return 'up'
    return 'open'


def _brow_mood(e):
    if e.brow_raise>.45:
        return 1
    if e.brow_inner<-.35 or e.brow_raise<-.35:
        return -1
    return 0


def _mouth_mode(e):
    if e.open<.17:
        return 'smile' if e.smile>.4 else 'flat'
    if e.round>.45:
        return 'o'
    if e.teeth>.6:
        return 'grit'
    return 'big' if e.open>.65 else 'open'


def _forward_painters(view,kit):
    """Return legacy head, eyes, brows, mouth and optional glasses painters."""
    if view=='front':
        head,eyes,brows,mouth=legacy.front_painters(kit,split_frames=True)
        return head,eyes,brows,mouth,lambda:legacy.front_frames(kit)
    if view=='front_3q':
        eyes,brows,mouth=legacy.face_painters(kit)
        return lambda:legacy._head(kit),eyes,brows,mouth,lambda:legacy._glasses(kit)
    head,eyes,brows,mouth=legacy_round.side_painters(kit)
    return head,eyes,brows,mouth,lambda:legacy_round._side_glasses(kit)


def head_parts(ctx,parts,joints):
    view=ctx.view.key
    if view in DRAWINGS:
        return _rear_parts(ctx,parts,joints)
    kit=VectorKit(f'girdle-{view}-legacy')
    head,eyes,brows,mouth,glasses=_forward_painters(view,kit)
    s=design_scale(ctx.fig)*ctx.cv.unit
    x,y=ctx.cv.xy(joints['neck'])
    flip=-1 if ctx.view.mirrored and view=='front' else 1
    # The legacy head's center and neck relation are authored in the same
    # design coordinates. Keep R3's size/attachment, not its redrawn anatomy.
    anchor=.8 if view!='front' else 0.
    tf=f'translate({x:.6f} {y:.6f}) scale({s*flip:.8f} {s:.8f}) translate({anchor} -11.0)'
    out=[p for p in parts if p.bone!='head' or p.name=='neck_upper']
    def add(name,z,xml,channel=None,default=None):
        if xml:
            out.append(Part(name,'head',z,[SvgFragment(xml,tf)],name.replace('_',' '),channel,default))
    add('head',50,head())
    if glasses is not None:
        add('glasses',56.2,glasses())
    expressions=face.expression_palette(ctx.fig.spec.face.expression_profile)
    for name,e in expressions.items():
        eye=eyes(_eye_mode(e))
        # Legacy open/up modes already have the authored pupil offset and
        # eyelid stroke. For additional native look channels shift only the
        # eye marks, not the lens, and keep the movement modest.
        dx=.40*e.gaze[0]*flip
        dy=.40*max(0.,-e.gaze[1])
        if dx or dy:
            eye=f'<g transform="translate({dx:.4f} {dy:.4f})">{eye}</g>'
        en,bn=face.eyes_part(name),face.brows_part(name)
        add(en,54.2,eye,en+'_vis',int(name=='neutral'))
        add(bn,54.3,brows(_brow_mood(e)),bn+'_vis',int(name=='neutral'))
    for name in face.TALKING:
        for vis in face.VISEMES:
            e=face.with_viseme(expressions[name],vis)
            mode=_mouth_mode(e)
            # The front legacy mouth maker has no distinct grit or o cel;
            # use its existing open shape rather than inventing a new style.
            if view=='front' and mode=='grit':
                mode='open'
            mn=face.mouth_part(name,vis)
            add(mn,54.6,mouth(mode),mn+'_vis',int((name,vis)==('neutral','rest')))
    # The native blink channel overlays an otherwise visible eye cel.
    # Cover just the interior of each lens before drawing legacy closed
    # marks. In the profile the translucent spectacle is painted afterward.
    tint=mix('#eaccb2','#edf0ec',104/255)
    if view=='front':
        lenses=((-3.4,-.6,2.05,2.05),(3.4,-.6,2.05,2.05))
    elif view=='front_3q':
        lenses=((*legacy.NEAR_EYE,2.18,2.18),(*legacy.FAR_EYE,1.13,1.42))
    else:
        lenses=((6.7,0.,1.85,1.6),)
        tint='#eaccb2'
    blink=''.join(oval(*lens,tint) for lens in lenses)+eyes('closed')
    add('face_blink',55.9,blink,'face_blink_vis',0)
    return out
