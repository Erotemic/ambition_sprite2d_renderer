"""Waist-suspended coat panels and their cheap, pose-driven articulation.

A closed long coat is two broad, overlapping front/rear shells, NOT a tube
around each leg. Both hang from one waist pivot. The authored rest shell
provides clearance; the motion pass follows the envelope of the solved legs
and gathers the cloth when both legs compress. No cloth simulation, special
runtime renderer, or additional limb IK is required.
"""
from __future__ import annotations

import math
from bisect import bisect_right
from dataclasses import replace

from .geometry import wrap180, smoothstep, loft_region, lerp
from .garment import GarmentLoft

PANEL_BONES = ("outer_drape_front", "outer_drape_back")
SKIRT_BONE = "bottom_drape"
CLOTH_BONES = (*PANEL_BONES, SKIRT_BONE)
# The shape bank is small and uses native part visibility. A variant is
# (forward fullness, rear fullness), in units of a moderate stride. Both
# sides retain the same waist; each row is an entire opaque skirt drawing.
SKIRT_SHAPES = ((0, 0), (1, 0), (0, 1), (1, 1), (2, 0), (0, 2), (2, 1), (1, 2), (2, 2))
SKIRT_VIS = tuple(f'bottom_drape_shape_{i}_vis' for i in range(len(SKIRT_SHAPES)))

#: A skirt hangs, goes over raised knees while its wearer sits down, or lies in
#: the lap. Each is an entire drawing; one shows at a time.
SEATED_VIS = ('skirt_hangs_vis', 'skirt_half_sits_vis', 'skirt_sits_vis')
SWAP_VIS = (*SKIRT_VIS, *SEATED_VIS)


def seated_channels(world, rest):
    """Which of the :data:`SEATED_VIS` drawings covers the posed legs: by how far
    both thighs are raised, as a part of the thigh's own drop at rest."""
    def drop(pose, side):
        return pose[f'{side}_leg_l'].origin[1] - pose[f'{side}_leg_u'].origin[1]
    raised = max(drop(world, side) / max(1e-6, drop(rest, side)) for side in ('near', 'far'))
    shown = 0 if raised > .62 else 1 if raised > .3 else 2
    return {name: float(i == shown) for i, name in enumerate(SEATED_VIS)}


def hanging_enabled(outfit) -> bool:
    long = outfit.outer_length != "hip" and outfit.outer_vent == 0.
    if outfit.outer_drape == "open_hanging":
        return long and outfit.outer == "coat" and outfit.outer_open
    return (long and outfit.outer_drape == "hanging"
            and outfit.outer in ("coat", "robe") and not outfit.outer_open)


def sewn_open_coat(outfit) -> bool:
    """Open tailored coats whose panels share the moving waist seam."""
    return (hanging_enabled(outfit) and outfit.outer_drape == "open_hanging"
            and outfit.outer_finish in ("formal_piped", "frock_coat", "lab_coat"))


def panel_margin(front: bool):
    """Wide overlapping panels: no seam down the middle of either axial view.

    The overlap around both flanks leaves room for the panels to swing apart
    without opening a hole immediately below their common waist attachment.
    """
    centre = 0. if front else 180.
    return lambda a, y: (147. - abs(wrap180(a-centre))) * .20


def hanging_loft(fig, loft, *, skirt=False):
    """Let a continuous skirt release toward the hem in both dimensions.

    Extend the existing fitted skirt profile rather than construct a second
    waist. The additional clearance goes to the lower cloth, not the body.
    """
    def section(y):
        r = loft.section(y)
        t = smoothstep(fig.y_belt, loft.bottom, y)
        return replace(r, rx=r.rx + (3.4 if skirt else 2.2)*fig.k*t,
                       rzf=r.rzf + (10.0 if skirt else 7.0)*fig.k*t,
                       rzb=r.rzb + (9.0 if skirt else 7.0)*fig.k*t)
    return GarmentLoft([r.y for r in loft.keys], section)



def soft_skirt_loft(fig, fitted):
    """A continuous bias-cut silhouette, supported at the waist and hips.

    The classic cut copies the hip and crotch rings before flaring. That
    makes even a loose garment change slope sharply at the hips. Fit a
    single smooth radius curve per axis instead. All axes share one height
    parameter; the waist, pivot and (when feasible) requested hem stay put.
    Use the fitted upper skirt as a sampled clearance envelope, not as the
    shape itself. If a very wide hip needs more cloth, enlarge the hem rather
    than introduce a local kink. The same loft feeds paint and pose fitting.
    """
    old = hanging_loft(fig, fitted, skirt=True)
    return smooth_cloth_release(fig, fitted, old.section(old.top),
                                old.section(old.bottom), [r.y for r in old.keys])


def smooth_cloth_release(fig, fitted, waist, hem, heights, *, skirt=True):
    """Fit a smooth waist-to-hem release to a sampled clearance envelope.

    Shared by skirts and long tailored coats; the caller supplies the
    attachment ring, cut hem and the garment/body envelope to clear.
    """
    top, bottom = waist.y, hem.y
    length = bottom-top
    hip_end = min(bottom, fig.y_crotch)
    samples = [fitted.section(lerp(top, hip_end, i/64)) for i in range(1,65)]
    # A smooth front-loaded release provides hip clearance without a
    # horizontal hip plateau. All radii increase monotonically.
    tau = .14
    def release(t):
        return -math.expm1(-t/tau)/(-math.expm1(-1./tau))
    def centre(t):
        return lerp(waist.cl,hem.cl,t), lerp(waist.cz,hem.cz,t)
    def support(r, axis):
        t=(r.y-top)/length
        cx,cz=centre(t)
        if axis=='rx': return r.rx+abs(r.cl-cx)
        if axis=='rzf': return r.rzf+r.cz-cz
        return r.rzb-r.cz+cz
    curves={}
    for axis in ('rx','rzf','rzb'):
        a,b=getattr(waist,axis),getattr(hem,axis)
        # Limit extreme cuts to a smooth but moderately fast upper release.
        # Increase the whole garment's flare if the original hem is too
        # narrow to clear the sampled body support with this limit.
        cap=.72
        needed=max((support(r,axis)-a)/max(1e-8,lerp((r.y-top)/length,release((r.y-top)/length),cap))
                   for r in samples)
        delta=max(b-a,needed,0.01*fig.k)
        weights=[]
        for r in samples:
            t=(r.y-top)/length
            e=release(t)-t
            if e>1e-8:weights.append(((support(r,axis)-a)/delta-t)/e)
        q=min(cap,max(.04,*weights))
        curves[axis]=(a,delta,q)
    def section(y):
        t=(y-top)/length
        cx,cz=centre(t)
        # Keep the rounded upper ring shape, then release into a round hem.
        # Never track the abrupt square-to-round transition at the crotch.
        sq=lerp(max(waist.sq,2.4) if skirt else waist.sq,
                2.0 if skirt else hem.sq,smoothstep(.22,1.,t))
        radius={axis:a+d*lerp(t,release(t),q) for axis,(a,d,q) in curves.items()}
        return replace(waist,y=y,cl=cx,cz=cz,sq=sq,**radius)
    return GarmentLoft(heights,section)


def tailored_hanging_loft(fig, fitted, upper):
    """A long open coat uses one smooth cut from its fitted waist outward.

    Do not inherit the hip plateau/crotch kink of a leg-following garment.
    Preserve the upper shell at the waist and blend its derivative through
    a short attachment zone. The same shell is used by the overlap and
    the hanging panels, including their opening and piping.
    """
    old = hanging_loft(fig, fitted)
    top, bottom = old.top, old.bottom
    heights = sorted({r.y for r in old.keys} | {top+.035*fig.T})
    release = smooth_cloth_release(fig, upper, upper.section(top),
                                   old.section(bottom), heights, skirt=False)
    def section(y):
        a,b=upper.section(y),release.section(y)
        t=smoothstep(top,top+.035*fig.T,y)
        values={n:lerp(getattr(a,n),getattr(b,n),t)
                for n in ('rx','rzf','rzb','cl','cz','sq')}
        # Give the lower coat an earlier, quieter break away from the waist.
        # This preserves the sewn torso seam but avoids the body-hugging
        # belly pinch before the tails flare. Keep the bias modest so the
        # coat still reads tailored rather than bell-shaped.
        settle=smoothstep(top+.02*fig.T, top+.18*fig.T, y)
        ease=.085*fig.k*settle
        values['rx'] += .55*ease
        values['rzf'] += 1.00*ease
        values['rzb'] += .65*ease
        return replace(b, **values)
    return GarmentLoft(heights,section)


def formal_coat_release(ctx):
    """Resolve the same waist-hung shell for painting and pose authoring."""
    from .garment import outer_shell
    from .wear import outer_lower_loft

    if 'formal_coat_release' not in ctx.extra:
        upper = outer_shell(ctx)
        fitted = outer_lower_loft(ctx,base=upper)
        ctx.extra['formal_coat_release'] = tailored_hanging_loft(ctx.fig,fitted,upper)
    return ctx.extra['formal_coat_release']


def _local(point, origin, rotation):
    x, y = point[0]-origin[0], point[1]-origin[1]
    r = math.radians(-rotation)
    c, s = math.cos(r), math.sin(r)
    return c*x-s*y, s*x+c*y


def _leg_samples(world, rest, pivot, *, origin=None):
    """Sample the posed legs in the pelvis frame, relative to the waist."""
    spin = world['pelvis'].angle-rest['pelvis'].angle
    origin = world[pivot].origin if origin is None else origin
    samples = []
    for side in ('near', 'far'):
        # Sample most of the hanging cloth's span, not the foot/toe angle.
        def point(pose):
            a = pose[f'{side}_leg_l'].origin
            b = pose[f'{side}_leg_foot'].origin
            return (a[0]*.30+b[0]*.70, a[1]*.30+b[1]*.70)
        x, y = _local(point(world), origin, spin)
        x0, y0 = _local(point(rest), rest[pivot].origin, 0.)
        samples.append((x-x0, y/max(y0, 1e-6), y0))
    return samples


def sewn_waist_channels(world, rest, panel_bones=PANEL_BONES):
    """Place each pelvis-parented panel at the torso's moved waist seam.

    Its rest attachment is shared by the torso overlap and lower coat.
    The torso can lean about a higher pivot than this seam, so simply
    keeping the panel's pelvis-relative translation fixed would pull the
    sewn edges apart. Use ordinary existing parent-local offset channels;
    panels still swing independently and remain attached to the pelvis.
    """
    targets, out = {}, {}
    for bone in panel_bones:
        rest_origin = rest[bone].origin
        target = world['torso'].to_world(_local(rest_origin,rest['torso'].origin,rest['torso'].angle))
        unshifted = world['pelvis'].to_world(_local(rest_origin,rest['pelvis'].origin,rest['pelvis'].angle))
        dx,dy = _local(target,unshifted,world['pelvis'].angle)
        out[f'bone.{bone}.x'],out[f'bone.{bone}.y'] = dx,dy
        targets[bone] = target
    return targets,out


def cloth_channels(world, rest, view, *, px_per_cm: float, panel_bones=PANEL_BONES,
                   open_front=False, joined_waist=False) -> dict[str, float]:
    """Drive the independent panels of a hanging coat from final leg IK."""
    if not all(b in world and b in rest for b in panel_bones):
        return {}
    targets,out = sewn_waist_channels(world,rest,panel_bones) if joined_waist else ({},{})
    samples = _leg_samples(world, rest, panel_bones[0],origin=targets.get(panel_bones[0]))
    a, b = samples
    average = (a[0]+b[0])*.5
    # Only the sagittal projection distinguishes the front and rear panels.
    # At a straight-on view both respond to the same lateral movement.
    s = abs(view.s)
    direction = 1. if view.s >= 0. else -1.
    lead = max(a[0]*direction, b[0]*direction)*direction
    trail = min(a[0]*direction, b[0]*direction)*direction
    length = max(12.*px_per_cm, (a[2]+b[2])*.5)
    # One planted leg keeps the full length; with both knees compressed,
    # gather up the cloth. Keep a little fullness rather than hugging legs.
    compression = min(1., max(.58, max(a[1], b[1]) + .045))
    for bone, extreme in zip(panel_bones, (lead, trail)):
        displacement = (1.-s)*average + s*extreme
        swing = -.88*math.degrees(math.atan2(displacement, length))
        out[bone] = max(-29., min(29., swing))
        out[f'bone.{bone}.scale_y'] = compression
    return out


def trailing_hair_angle(world, rest, view, *, px_per_cm):
    """Small pose-driven secondary motion about an authored hair root.

    Keep the rear lock on the head, compensate some head tilt, and trail
    the mean leg displacement. This is a bounded procedural response, not
    inertial cloth simulation. Axial views get only modest lateral sway.
    """
    if 'ponytail' not in world or 'ponytail' not in rest:
        return 0.
    head = wrap180((world['head'].angle-world['torso'].angle)
                   -(rest['head'].angle-rest['torso'].angle))
    samples = _leg_samples(world, rest, 'pelvis')
    delta = sum(p[0] for p in samples)*.5
    length = max(12.*px_per_cm, sum(p[2] for p in samples)*.5)
    trail = .48*math.degrees(math.atan2(delta,length))
    return max(-11.,min(11.,-.45*head+trail))


def skirt_channels(world, rest, *, px_per_cm: float, soft=False) -> dict[str, float]:
    """A closed dress is one continuous shell, not two coat tails.

    Keep the common waist pivot, take the mean lateral displacement of the
    two legs, and gather the hem on compression or a large stride. A small
    swing gives weight to the fabric without exposing the underlying knees
    through a split between independently rotated panels. No new runtime
    deformation channel: use the existing bone rotation and vertical squash.
    """
    if SKIRT_BONE not in world or SKIRT_BONE not in rest:
        return {}
    a, b = _leg_samples(world, rest, SKIRT_BONE)
    length = max(12.*px_per_cm, (a[2]+b[2])*.5)
    average = (a[0]+b[0])*.5
    spread = abs(a[0]-b[0])/length
    swing = -.72*math.degrees(math.atan2(average, length))
    # Long strides release fabric at the hem instead of rotating the front
    # and rear edges away from each other. Ordinary walking stays full-length.
    gather = min(.12, .18*max(0., spread-.32))
    if soft:
        # During a wide step the lower folds gather and release, rather
        # than swinging the whole skirt like a single stiff pendulum.
        swing *= 1.-.24*smoothstep(.30,.95,spread)
        gather = min(.13, .13*smoothstep(.24,.90,spread))
    compression = min(1., max(.58, max(a[1],b[1])+.045-gather))
    return {SKIRT_BONE: max(-12.,min(12.,swing)),
            f'bone.{SKIRT_BONE}.scale_y': compression}


class FlowingSkirtLoft(GarmentLoft):
    """A waist-matched loft with gentle curved hem and stride release.

    The angular displacement is zero above the lower half. It is applied
    at every surface sample, including trim, outlines and pose-fit rows.
    """
    def __init__(self, heights, section, scale, front, rear):
        super().__init__(heights,section)
        self.scale, self.release = scale, (front,rear)

    def _at(self, k, alpha, sa, ca, out):
        x,y,z=super()._at(k,alpha,sa,ca,out)
        t=smoothstep(.48,1.,(k.y-self.top)/(self.bottom-self.top))
        f,b=self.release
        # The eased, asymmetric release follows whichever knee needs room.
        # Keep the long gown modestly curved even in the neutral shape.
        ripple=.50*math.cos(math.radians(4*alpha+18))+.23*math.cos(math.radians(7*alpha-24))
        # A released side lifts gently; the opposite hem remains weighted.
        rise=.68*(f*max(0.,ca)**2+b*max(0.,-ca)**2)
        return x,y+self.scale*t*(ripple-rise),z


def skirt_shapes(fig, loft):
    """Waist-matched closed lofts with fabric released by a forward/rear knee.

    The extra material is concentrated around the thigh/knee interval, not
    the waistband. Every view projects the same 3D variants. No leg-bound
    panels, per-view painting, or new deformation primitive in the runtime.
    """
    soft = fig.spec.outfit.bottom_cut == "soft_flared"
    base = soft_skirt_loft(fig, loft) if soft else hanging_loft(fig, loft, skirt=True)
    for front, rear in SKIRT_SHAPES:
        if front == rear == 0:
            yield (FlowingSkirtLoft([r.y for r in base.keys],base.section,fig.k,0,0)
                   if soft else base)
            continue
        def section(y, f=front, b=rear):
            r = base.section(y)
            t = (y-base.top)/(base.bottom-base.top)
            if soft:
                # Allow a lifted knee to release the upper fabric while
                # retaining enough fullness at the swinging hem.
                gain = smoothstep(.015,.31,t)*(1.-.16*smoothstep(.68,1.,t))
            else:
                gain = smoothstep(0., .36, t)*(1.-.38*smoothstep(.60, 1., t))
            return replace(r, rx=r.rx+3.5*max(f,b)*fig.k*gain,
                           rzf=r.rzf+12.*f*fig.k*gain,
                           rzb=r.rzb+12.*b*fig.k*gain)
        heights=[r.y for r in base.keys]
        yield (FlowingSkirtLoft(heights,section,fig.k,front,rear) if soft
               else GarmentLoft(heights,section))


def _outline_rows(view, loft, pivot, *, solid=True):
    """Horizontal extents of the actual projected closed silhouette.

    Precompute a small table once per view. The subsequent pose solver only
    interpolates these bounds in the skirt's local centimetre coordinates.
    """
    polys = loft_region(view, loft, loft.top, loft.bottom, solid=solid)
    polys = [[(x-pivot[0], y-pivot[1]) for x,y in poly] for poly in polys]
    bottom = max(y for poly in polys for _,y in poly)
    start = min(y for poly in polys for _,y in poly)
    n = max(2, math.ceil((bottom-start)/.5))
    ys, left, right = [], [], []
    for i in range(n+1):
        y = start + (bottom-start)*i/n
        crossings = []
        for poly in polys:
            for (x0,y0),(x1,y1) in zip(poly,poly[1:]+poly[:1]):
                if min(y0,y1)-1e-8 <= y <= max(y0,y1)+1e-8:
                    if abs(y1-y0)<1e-8:
                        crossings.extend((x0,x1))
                    else:
                        crossings.append(x0+(x1-x0)*(y-y0)/(y1-y0))
        if crossings:
            ys.append(y);left.append(min(crossings));right.append(max(crossings))
    return ys,left,right


def skirt_fit(fig, view):
    """Prepare the same skirt variants used by the garment painter."""
    from .drawkit import outfit_plan
    from .wear import skirt_loft
    o=fig.spec.outfit
    hem=outfit_plan(fig)['bottom_hem']
    flare=(1.12 if o.bottom=='skirt' else 1.28)+.55*o.bottom_flare
    loft=skirt_loft(fig,fig.y_belt,hem,.5,flare)
    r=loft.section(loft.top)
    pivot=view.project((r.cl,loft.top,r.cz))
    return tuple(_outline_rows(view,s,pivot,solid=o.bottom_cut != "soft_flared")
                 for s in skirt_shapes(fig,loft))


def _row_bounds(profile, y):
    ys,left,right=profile
    if y<ys[0] or y>ys[-1]:
        return None
    i=min(len(ys)-2,max(0,bisect_right(ys,y)-1))
    t=(y-ys[i])/(ys[i+1]-ys[i])
    return (left[i]+(left[i+1]-left[i])*t,
            right[i]+(right[i+1]-right[i])*t)


def skirt_shape_channels(world, rest, fig, profiles, channels, *, px_per_cm):
    """Choose the smallest complete cloth shape that encloses the posed legs.

    Sample thigh and upper-calf envelopes in the *final skirt-local frame*.
    Shoes and lower legs below the hem are allowed to show. If no authored
    shape covers an extreme pose, choose the least-overflow shape rather
    than silently stretch a leg or the waistband.
    """
    origin=world[SKIRT_BONE].origin
    angle=world['pelvis'].angle-rest['pelvis'].angle+channels[SKIRT_BONE]
    sy=channels[f'bone.{SKIRT_BONE}.scale_y']
    samples=[]
    for side in ('near','far'):
        points=[world[f'{side}_{b}'].origin for b in ('leg_u','leg_l','leg_foot')]
        for seg,ts in ((0,(.18,.36,.54,.72,.90,1.)),(1,(.14,.28,.42,.56,.70,.84))):
            for t in ts:
                a,b=points[seg:seg+2]
                x,y=_local((a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t),origin,angle)
                r=(fig.leg_r[seg]+(fig.leg_r[seg+1]-fig.leg_r[seg])*t)+.65*fig.k
                samples.append((x/px_per_cm,y/(sy*px_per_cm),r))
    # The hem is a tilted 3D ring; its projected lower fringe is not a
    # full-width cross section. Feet and the lowest calf interval emerge
    # below it naturally, so only demand coverage through the body of cloth.
    base_y = profiles[0][0]
    hem_limit = base_y[-1] - max(3.5*fig.k, .11*(base_y[-1]-base_y[0]))
    def error(profile):
        overflow=0.
        for x,y,r in samples:
            # Keep the waist fitted; the hip/seat layer covers the root.
            if y<(.07 if fig.spec.outfit.bottom_cut == "soft_flared" else .12)*fig.T or y>hem_limit:continue
            bounds=_row_bounds(profile,y)
            if bounds is not None:
                a,b=bounds
                overflow=max(overflow,a-(x-r),(x+r)-b)
        return overflow
    errors=[error(p) for p in profiles]
    # Permit a sub-outline-width tolerance. Prefer the least released
    # shape, with deterministic ordering among equally suitable variants.
    eligible=[i for i,e in enumerate(errors) if e<=.45*fig.k]
    index=eligible[0] if eligible else None
    if index is not None and fig.spec.outfit.bottom_cut == "soft_flared":
        # Coverage still takes precedence. Give the hem a modest release
        # in energetic poses even when the base silhouette already fits.
        # A quiet or resting pose retains the fitted neutral variant.
        a,b=_leg_samples(world,rest,SKIRT_BONE)
        spread=abs(a[0]-b[0])/max(12.*px_per_cm,(a[2]+b[2])*.5)
        compression=max(0.,1.-max(a[1],b[1]))
        activity=max(spread,1.5*compression)
        desired=1 if activity>.40 else 0
        if activity>.90: desired=2
        if desired:
            # Prefer the smallest additional release. Never trade leg
            # coverage for motion or introduce a partly visible shape.
            index=next((i for i in eligible if sum(SKIRT_SHAPES[i])>=desired),index)
    if index is None:
        index=min(range(len(errors)),key=errors.__getitem__)
    return {name:float(i==index) for i,name in enumerate(SKIRT_VIS)}


def hold_skirt_tracks(clips):
    """Native complete-part alternatives must switch atomically, not fade.

    Called after the standard motion compiler. Use its actual frame clock,
    including any resampling, rather than the rounded interpolation times.
    """
    for title, clip in clips.items():
        if not title.startswith('chair_'):
            # The lap is drawn for a chair. Each other row keeps the skirt that hangs.
            for name in SEATED_VIS:
                clip['channels'].pop(name, None)
        n=clip['frames']
        denominator=n if clip['loop'] else max(1,n-1)
        for name in SWAP_VIS:
            track=clip['channels'].get(name,{})
            if 'keys' in track:
                keys=track['keys']
                if len(keys)!=n:
                    raise ValueError('skirt swap does not match clip frame clock')
                track['keys']=[[i/denominator,value,'hold'] for i,(_,value,_) in enumerate(keys)]
