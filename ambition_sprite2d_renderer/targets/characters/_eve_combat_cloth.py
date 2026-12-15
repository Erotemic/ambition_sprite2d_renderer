"""Eve's layered, movement-friendly clothes and authored cloth follow-through.

The dress is a continuous skirt using the ordinary CharGen fit/shape bank;
opaque tights use the same articulated leg geometry. Two overlapping rear
cloak leaves are sewn beneath the stationary shoulder mantle. Their pivots
and follow-through are local art, never a change to the actor's collision.
"""
from dataclasses import replace
import math

from ...chargen.draw import body_parts, zmap_for
from ...chargen.drawkit import Part
from ...chargen.geometry import lerp, smoothstep
from ...chargen.mantle import drape_point, fit
from ...chargen.svgout import shade, light
from ...authoring.rigdoc import sample_channel_spec
from ...authoring.secondary_motion import lagged_rotation_track
from ...experiments.mallory_mesh import eve_chargen as art

TIGHTS = '#51405d'
CLOTH = '#754681'
LINING = '#43294f'
TRIM = '#c69aaf'


def head_and_tights(ctx, parts, joints):
    """Paint the entire leg surface as opaque fabric, preserving the knee
    silhouette backing, bone names and depth groups. The boots stay above it.
    No second body, skin feature toggle or geometry change is necessary.
    """
    zmap=zmap_for(ctx.view,ctx.plan['tucked'])
    painted=body_parts(replace(ctx,skin=TIGHTS,skin_sh=shade(TIGHTS,.16),
                              skin_dk=shade(TIGHTS,.34)),zmap)
    legs={p.name:p.els for p in painted if p.bone.endswith(('_leg_u','_leg_l','_leg_foot'))}
    parts=[replace(p,els=legs[p.name]) if p.name in legs else p for p in parts]
    return art.head_parts(ctx,parts,joints)


def cloak_parts(ctx,zmap):
    f=ctx.fig;v=ctx.view;T=f.T;k=f.k
    dims=fit(ctx,art.mantle_style())
    out=[]
    # Two leaves overlap at the spine. The seam is sewn underneath the
    # existing mantle, which retains its collar, clasp and arm clearance.
    for side,sign in (('right',-1.),('left',1.)):
        center=sign*139.
        a0=center-45.;a1=center+45.
        root=drape_point(math.radians(center),.57,**dims)
        def at(u,t):
            a=math.radians(lerp(a0,a1,u))
            c,s=math.cos(a),math.sin(a)
            x0,y0,z0=drape_point(a,.60,**dims)
            # Keep the first third fitted and flare away from the hips.
            wave=smoothstep(.16,1.,t)
            x=lerp(x0, s*(dims['shoulder_x']*.94+5.0*k),wave)
            z=lerp(z0,c*(dims['shoulder_z']+9.5*k)-3.5*k,wave)
            # Curved asymmetric hem; the free ends reach almost to the knee.
            hem=f.y_belt+T*(.47+.24*math.sin(math.pi*u)**.75)
            y=lerp(y0,hem,t)
            return ctx.p((x,y,z))
        us=[i/20 for i in range(21)]
        ts=[i/18 for i in range(19)]
        def strip(lo,hi,ua=0.,ub=1.):
            uu=[lerp(ua,ub,u) for u in us]
            return [at(u,lo) for u in uu]+[at(ub,lerp(lo,hi,t)) for t in ts[1:]]+[
                at(u,hi) for u in reversed(uu[:-1])]+[at(ua,lerp(hi,lo,t)) for t in ts[1:-1]]
        p=ctx.new();outer=v.c<0 or v.facing(center)>.05
        base=CLOTH if outer else LINING
        p.region([strip(0.,1.)],base,outline=.56)
        p.flat([strip(.20,.93,.10,.31)],shade(base,.22))
        p.flat([strip(.18,.92,.34,.46)],light(base,.13))
        p.flat([strip(.28,.92,.74,.92)],shade(base,.14))
        p.flat([strip(.91,1.)],LINING)
        p.flat([strip(.925,.967)],TRIM)
        for u in (0.,1.):
            p.line([at(u,t) for t in ts if t>=.18],shade(TRIM,.12),.53*k,fixed=True,smooth=False)
        bone='eve_cloak_'+side
        # Draw the exterior behind the actor from the front and in its
        # proper garment band from the rear, under the stationary mantle.
        z=(32.5 if v.c<-.35 else 1.45)+.25*(v.facing(center)+1.)/2.
        out.append(Part(bone,bone,z,p.els,'Eve rear cloak leaf',
                        attachment=('torso',ctx.p(root)),depth_layer='fixed'))
    return out


def animate(compiled,view,doc,clocks):
    """Secondary cloth motion on ordinary rig rotation channels. React to
    torso/root movement plus the authored direction of a move. No physics
    or hitbox changes, and no repeated snapping on idle/talk loops.
    """
    bones={b['name'] for b in doc['bones']}
    for name,clip in compiled.items():
        ch=clip['channels'];loop=clip['loop'];n=clip['frames']
        count=n if loop else max(1,n-1)
        times=[i/count for i in range(count if loop else count+1)]
        movement={'run':15.,'dash':24.,'walk':5.,'fight_walk':8.,'crawl':5.}.get(name,0.)
        peak={'dash_attack':29.,'special_side':36.,'special_up':26.,
              'smash_forward':20.,'smash_up':17.,'smash_down':15.,
              'attack_down':15.,'air_forward':20.,'air_back':-19.,
              'air_neutral':15.,'air_up':19.,'air_down':-14.,
              'special_neutral':15.,'special_down':8.}.get(name,10. if name in clocks else 0.)
        for side,response,factor in (('right',.13,1.),('left',.19,.83)):
            bone='eve_cloak_'+side
            if bone not in bones:continue
            delay=lagged_rotation_track(clip,{'torso':.80,'pelvis':.30,'root_y':1.3*abs(view.s)},
                response_seconds=response,limit=25.,rest_drivers={'torso':-.75},rest_limit=22.)
            vals=[]
            for t in times:
                # Lag the crest until after the active frames. Settle the
                # extra movement to zero at both one-shot endpoints.
                active=0.
                if name in clocks:
                    a,b,total=clocks[name]
                    crest=min(.90,(b+(3 if side=='right' else 5))/total)
                    active=smoothstep(0.,max(.05,crest),t)*(1.-smoothstep(crest,1.,t))
                travel=(movement+peak*active)*view.s*factor
                val=sample_channel_spec(delay,t,loop)+travel
                vals.append([t,max(-36.,min(42.,val)),'linear'])
            ch[bone]={'keys':vals}
        # The existing shoulder underlap solver owns coverage. We deliberately
        # leave its arm-following channels and skirt coverage bank untouched.
    return compiled
