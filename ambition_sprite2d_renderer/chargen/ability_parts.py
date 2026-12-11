"""Opt-in vector ability art bound to existing rig bones and visibility tracks.

Coordinates are in the legacy painter's local design units, scaled by the
character's head size. No runtime effects, hitboxes or item IK are implied.
"""
from dataclasses import replace
import math
from .drawkit import Part
from .draw import grip_point
from .legacy_vector import VectorKit
from .svgout import SvgFragment


def visible(pose, **channels):
    """Explicit channel values on pose keys; ordinary clips leave art hidden."""
    return replace(pose, extra={**pose.extra, **{'ability_'+name+'_vis': float(v) for name,v in channels.items()}})


def ability_part(ctx, name, paint, *, anchor='head', offset=(0., 0.), size=1., z=80.):
    """Attach editable vector art to the head, torso or physical hand grip.

    ``offset`` is in local design units in the rest drawing; the bone moves
    the part throughout the animation. Each view has independent SVG IDs.
    """
    fig=ctx.fig
    if anchor in ('near_grip','far_grip'):
        point=grip_point(fig,'right' if anchor=='near_grip' else 'left')
    elif anchor=='head':
        point=fig.joints['neck']
    elif anchor=='torso':
        point=fig.joints['waist']
    else:
        raise ValueError(f'unsupported ability anchor {anchor}')
    x,y=ctx.cv.xy(ctx.p(point)); scale=fig.hh/25.4*ctx.cv.unit
    k=VectorKit(f'ability-{ctx.view.key}-{name}')
    tf=f'translate({x:.6f} {y:.6f}) scale({scale:.8f}) translate({offset[0]} {offset[1]}) scale({size:.8f})'
    return Part(name,anchor,z,[SvgFragment(paint(k),tf)],name.replace('_',' '),'ability_'+name+'_vis',0)


def ground_part(ctx, name, paint, *, at, size=1., z=80.):
    """Editable effect planted in stage space rather than dragged by a hand.

    ``at`` is in the same world cm as a WorldHand goal. The projected compiler
    cancels pelvis motion on the shared stage_ground auxiliary bone.
    """
    point=ctx.p(at)
    x,y=ctx.cv.xy(point); scale=ctx.fig.hh/25.4*ctx.cv.unit
    k=VectorKit(f'ability-{ctx.view.key}-{name}')
    tf=f'translate({x:.6f} {y:.6f}) scale({scale*size:.8f})'
    return Part(name,'stage_ground',z,[SvgFragment(paint(k),tf)],name.replace('_',' '),
                'ability_'+name+'_vis',0,attachment=('pelvis',ctx.p((0.,0.,0.))),depth_layer='fixed')


def glyph(k, symbols, size, fill, dark, strokes):
    """Shared font-independent stroke vocabulary, also used by legacy effects."""
    wide,gap=size*.6,size*.3
    total=len(symbols)*wide+(len(symbols)-1)*gap
    def paint(d):
        for color,width in ((dark,size*.26),(fill,size*.13)):
            for i,symbol in enumerate(symbols):
                for line in strokes[symbol]:
                    k.stroke(d,[(i*(wide+gap)-total/2+x*wide,(y-.5)*size)
                                for x,y in line],color,width)
    return k.piece(('glyph',tuple(symbols),size,fill,dark),paint)


def pointing_hand_parts(ctx, zmap):
    """Opt into the existing handgen pointing pose on either physical hand."""
    from .draw import draw_hand, modeled_hands
    if not modeled_hands(ctx.fig):
        raise ValueError('pointing hands require modeled hands')
    return [Part(f'{depth}_hand_point',f'{depth}_grip',zmap[f'{depth}_arm_hand'],
                 draw_hand(ctx,side,'point'),f'Hand - {depth.title()} (point)',
                 f'{depth}_hand_point_vis',0)
            for depth,side in (('near','right'),('far','left'))]


def visibility_tracks(clip):
    """Compile ability switches on the authored clock, not the per-view FK samples.

    Projected poses may be oversampled differently for each view. All effect
    alternatives must nevertheless switch at exactly the same phase. The
    switch is the midpoint of the eased pose interval (smoothstep preserves it).
    """
    names=sorted({k for _,pose in clip.keys for k in pose.extra
                  if k.startswith('ability_') and k.endswith('_vis')})
    tracks={}
    for name in names:
        value=float(clip.keys[0][1].extra.get(name,0.))
        keys=[[0.,value,'hold']]
        for (a,_),(b,pose) in zip(clip.keys,clip.keys[1:]):
            next_value=float(pose.extra.get(name,0.))
            if next_value not in (0.,1.) or value not in (0.,1.):
                raise ValueError('ability visibility must be binary')
            if next_value!=value:
                keys.append([(a+b)/2.,next_value,'hold'])
                value=next_value
        tracks[name]={'const':value} if len(keys)==1 else {'keys':keys}
    return tracks


def grip_part(ctx, zmap, name, paint, *, side='right', offset=(0., 0.),
              angle=0., size=1., behind=True, effect=False):
    """A rigid visual prop with its design +x along the resting palm.

    The authored grip is the origin, not the wrist or the artwork bounds.
    All artwork, including a prop-local effect, follows the same solved FK
    grip. The angle and offset are local design units. The ordinary limb
    depth group keeps the prop behind or in front of its own hand. This is
    not runtime item IK; no independent weapon or finger constraints are
    introduced. The prop itself is rigid (not axially squashed like fingers).
    """
    from .draw import _hand_frame
    from .geometry import add3
    if side not in ('right','left'):
        raise ValueError('physical grip side must be right or left')
    if not all(math.isfinite(v) for v in (*offset,angle,size)) or size<=0.:
        raise ValueError('invalid grip artwork transform')
    depth='near' if side=='right' else 'far'
    w,axis,*_=_hand_frame(ctx.fig,side)
    a,b=ctx.p(w),ctx.p(add3(w,axis))
    theta=math.degrees(math.atan2(b[1]-a[1],b[0]-a[0]))
    x,y=ctx.cv.xy(ctx.p(grip_point(ctx.fig,side)))
    scale=ctx.fig.hh/25.4*ctx.cv.unit
    k=VectorKit(f'grip-{ctx.view.key}-{name}')
    tf=(f'translate({x:.6f} {y:.6f}) rotate({theta+angle:.8f}) '
        f'scale({scale:.8f}) translate({offset[0]} {offset[1]}) scale({size:.8f})')
    z=zmap[f'{depth}_arm_hand']+(-.1 if behind else .1)
    return Part(name,f'{depth}_grip',z,[SvgFragment(paint(k),tf)],
                name.replace('_',' '),'ability_'+name+'_vis',0,
                depth_layer='fixed' if effect else None)


def transfer_visibility(compiled, *, held, worn):
    """Drive a default-visible worn part from its complementary held track.

    Both locations switch on the authored clock. Missing held tracks mean
    the original worn part stays visible; no extra runtime channel semantics.
    """
    for clip in compiled.values():
        channels=clip['channels']
        track=channels.get(held)
        if track is None:
            continue
        if 'const' in track:
            inverse={'const':1.-track['const']}
        else:
            inverse={'keys':[[t,1.-v,e] for t,v,e in track['keys']]}
        if worn in channels and channels[worn]!=inverse:
            raise ValueError(f'conflicting transfer channel {worn}')
        channels[worn]=inverse
    return compiled


def vector_burst(k, radius, fill, dark, rays=8):
    """Outlined radial strokes; unlike the raster chalk solid, no mask needed."""
    def paint(d):
        for i in range(rays):
            a=math.tau*(i+.5)/rays
            dx,dy=math.cos(a)*radius,math.sin(a)*radius
            points=[(.52*dx,.52*dy),(dx,dy)]
            k.stroke(d,points,dark,1.8)
            k.stroke(d,points,fill,.85)
    return k.piece(('vector_burst',radius,rays),paint)
