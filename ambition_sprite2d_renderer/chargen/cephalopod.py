"""Shell-less, octopus-inspired humanoid head in chargen's body frame.

Like the nautilus, this is a projected soft head with expression/viseme
parts. Eight muscular oral arms have fixed-length centreline links and a
ventral sucker surface. The humanoid tool-using limbs remain ordinary
chargen limbs: this is a fictional anthropomorphic species, not a zoological
model of an octopus. The oral arms deform with the existing face channels.
"""
from __future__ import annotations

import math
from ..core.curves import catmull_rom
from .drawkit import Part, shaded_region, surface_line
from .face import TALKING, VISEMES, eyes_part, mouth_part, with_viseme
from .geometry import add3, cross3, lerp2, loft_region, norm3, scale3, sub3, wrap180
from .svgout import FINE, light, mix, shade

# From lateral sensory arms to the inner oral pair. Each tuple supplies
# azimuth, root height, length/head height, radial direction, and the bend
# angles (degrees from down) of the equal-length centreline links.
ARM_PROFILES = (
    (76., .64, 1.29, .82, (57, 47, 33, 15, -5, 2, 30, 67, 114, 158)),
    (53., .72, 1.49, .58, (20, 19, 17, 12, 6, -8, -22, -35, -56, -94)),
    (32., .77, 1.20, .46, (15, 9, -6, -16, -5, 16, 45, 85, 132, 176)),
    (11., .82, .93, .21, (8, 1, -7, -14, -10, 9, 38, 70, 110, 155)),
)


def arm_axes(fig, expression):
    """Eight constant-length chains in object space, in stable pair order."""
    h = fig.hh
    for pair, (alpha, f, length, lateral, angles) in enumerate(ARM_PROFILES):
        for sign in (-1., 1.):
            root = fig.head.point(sign * alpha, fig.fy(f), -.082*h)
            axis = [root]
            # Each arm has its own radial plane. Its forward component keeps
            # the hanging crown away from the neck/torso in the profile.
            horizontal = (sign*lateral, 0., math.sqrt(1.-lateral*lateral))
            step = length*h*fig.spec.head.muzzle/len(angles)
            for i, angle in enumerate(angles):
                u = i/(len(angles)-1)
                # Distal flex, not scaling. Both eyes/arms share emotion
                # and speech, but the arms retain their distinct launch axes.
                # Distinct responses for the long hanging arms and the hooks.
                flex = (19., -22., 31., 39.)[pair]*expression.open
                flex += (17., -14., 23., 12.)[pair]*expression.smile
                flex += (7., -12., 8., 24.)[pair]*expression.round
                angle += flex*u*u
                a = math.radians(angle)
                axis.append(add3(axis[-1], (step*horizontal[0]*math.sin(a),
                                             step*math.cos(a),
                                             step*horizontal[2]*math.sin(a))))
            yield pair, sign, axis


def _smooth_axis(knots):
    """Sample the same spatial spline in every view."""
    out = []
    for i in range(len(knots)-1):
        p = [knots[min(len(knots)-1,max(0,j))] for j in (i-1,i,i+1,i+2)]
        for k in range(4):
            out.append(tuple(catmull_rom(*(q[d] for q in p), k/4) for d in range(3)))
    return out+[knots[-1]]


def arm_radius(h, pair, t):
    # Broad muscular roots and a fine, tapered tip.
    return h*(.137, .121, .106, .087)[pair]*(.035+.965*(1-t)**.87)


def _arm(ctx, pt, pair, sign, knots):
    """Tapered curved tube with a projected ventral sucker row.

    The ribbon silhouette is the camera-facing envelope of the circular
    cross sections. Suction cups are placed in the local ventral plane,
    not stamped onto the screen or always shown on the visible side.
    """
    h=ctx.fig.hh; skin=ctx.skin; axis=_smooth_axis(knots)
    pts=[ctx.p(q) for q in axis]; left=[]; right=[]; frames=[]
    lateral=ARM_PROFILES[pair][3]
    plane=norm3((math.sqrt(1.-lateral*lateral),0.,-sign*lateral))
    for i,(p,(x,y)) in enumerate(zip(axis,pts)):
        j,k=max(0,i-1),min(len(pts)-1,i+1)
        dx,dy=pts[k][0]-pts[j][0],pts[k][1]-pts[j][1]
        n=math.hypot(dx,dy) or 1.;t=i/(len(pts)-1)
        r=arm_radius(h,pair,t)
        left.append((x-dy*r/n,y+dx*r/n));right.append((x+dy*r/n,y-dx*r/n))
        tangent=norm3(sub3(axis[k],axis[j])); ventral=norm3(cross3(plane,tangent))
        frames.append((p,tangent,ventral,r))
    # Match the oral crown and leave the buried attachment uninked.
    col=mix(skin,'#b9a0b0',.19)
    if ctx.view.s*sign>.18:col=shade(col,.13)
    dark=mix(shade(col,.24),'#6b516d',.16)
    pale=mix(col,'#e3b5a0',.68)
    for i in range(5):
        t=math.sin((i+1)*math.pi/10)
        left[i]=lerp2(pts[i],left[i],t);right[i]=lerp2(pts[i],right[i],t)
    edge=shade(col,.55)
    pt.line(left[6:]+right[-1:],edge,.022*h,smooth=False,fixed=True)
    pt.line(right[6:],edge,.022*h,smooth=False,fixed=True)
    pt.flat([left+right[::-1]],col)
    rail=[lerp2(a,b,.58+.42*max(0.,1-i/11)) for i,(a,b) in enumerate(zip(left,right))]
    pt.flat([right+rail[::-1]],dark)
    hi0=[lerp2(a,b,.14+.12*max(0.,1-i/10)) for i,(a,b) in enumerate(zip(left,right))]
    hi1=[lerp2(a,b,.31-.05*max(0.,1-i/10)) for i,(a,b) in enumerate(zip(left,right))]
    pt.flat([hi0[6:-2]+hi1[6:-2][::-1]],light(col,.18))
    # Staggered sucker rows on the actual ventral surface, not screen dots.
    for row, offset in enumerate((-24.,24.)):
        rads=math.radians(offset)
        for i in range(7+2*row,len(frames)-5,4):
            p,tangent,ventral,r=frames[i]
            across=norm3(cross3(tangent,ventral))
            normal=norm3(add3(scale3(ventral,math.cos(rads)),scale3(across,math.sin(rads))))
            if ctx.view.depth(normal)<.32:continue
            width=norm3(cross3(tangent,normal));center=add3(p,scale3(normal,r*.90))
            def oval(factor, along=0.):
                return [ctx.p(add3(center,add3(scale3(width,r*.39*factor*math.cos(a)),
                             scale3(tangent,r*(along+.41*factor*math.sin(a)))))) for a in
                        (math.tau*j/14 for j in range(14))]
            pt.flat([oval(1.)],pale)
            pt.flat([oval(.58)],shade(pale,.48))
            pt.flat([oval(.27,-.11)],light(pale,.20))
    for i in (10,17,25,31):
        if i>=len(pts)-3:continue
        a,b=left[i],right[i];q=lerp2(a,b,.29+.10*math.sin(pair*4+i))
        r=arm_radius(h,pair,i/(len(pts)-1))*.20
        pt.dot(q,r,mix(col,'#d7a99d',.56))


def head_parts(ctx):
    """The rounded mantle is a true loft; markings follow its surface."""
    fig=ctx.fig;h=fig.hh;hd=fig.head;skin=ctx.skin;pt=ctx.new()
    shaded_region(ctx,pt,hd,hd.top,hd.bottom,skin,shade_frac=.22,shade_cap=.12*h,lit=True)
    # A warm oral crown follows the head surface and blends into the arms.
    for inset, tone in ((0., .08), (.055, .14), (.105, .19)):
        def oral(a,y):
            f=(y-fig.crown)/h
            edge=.49+.21*math.sin(math.radians(a))**2+inset
            return min((f-edge)*h,(1.02-f)*h,
                       (109.-abs(wrap180(a)))*.08*h)
        pt.flat(loft_region(ctx.view,hd,fig.fy(.43),hd.bottom,oral),mix(skin,'#b9a0b0',tone))
    # Sculptural folds under and around the eye sockets.
    for sign in (-1,1):
        for path in (((19,.42),(30,.34),(45,.30),(60,.34),(76,.43)),
                     ((29,.59),(43,.64),(61,.63),(79,.56)),
                     ((58,.70),(78,.75),(102,.73),(120,.64))):
            for run in surface_line(ctx,hd,[(sign*a,fig.fy(f)) for a,f in path],out=.04,thresh=.24):
                pt.line(run,shade(skin,.24),.009*h)
    # Organic, varied chromatophores distributed over the curved mantle.
    for row in range(6):
        f=.075+row*.105
        for j in range(13):
            a=-180+360*j/13+12*math.sin(row*3.7+j*2.1)
            ff=f+.033*math.sin(j*5+row*3)
            if abs(wrap180(a))<79 and ff>.29:continue
            ra=3.0+6.2*(.5+.5*math.sin(j*8+row*3))
            rf=.018+.036*(.5+.5*math.sin(j*3-row*6))
            if ctx.view.facing(a)<.40 or min(ctx.view.facing(a-ra),ctx.view.facing(a+ra))<.12:continue
            if fig.fy(ff-rf)<=hd.top or fig.fy(ff+rf)>=hd.bottom:continue
            def spot(k):
                return [ctx.p(hd.point(a+k*ra*math.cos(t)*(1+.12*math.sin(3*t+j)),fig.fy(ff+k*rf*math.sin(t)*(1+.12*math.cos(3*t+row))),.035))
                        for t in (math.tau*i/16 for i in range(16))]
            col=mix(skin,('#d5a59d' if (j+row)%3 else '#60647f'),.34+.15*math.sin(j+row))
            pt.flat([spot(1.)],col,smooth=True)
            if (j+row)%4==0:pt.flat([spot(.47)],mix(col,skin,.46),smooth=True)
    return [Part('head','head',50.,pt.els,'Cephalopod mantle and oral crown')]


def _eye(ctx,pt,sign,e,blink=False):
    """Hooded, expressive eyes with a long horizontal pupil."""
    fig=ctx.fig;h=fig.hh;skin=ctx.skin
    a=sign*fig.face['eye_alpha'];rad=math.radians(a)
    if ctx.view.facing(a)<.22:return
    root=fig.head.point(a,fig.fy(fig.face['eye_f']),.017*h)
    u=(math.cos(rad),0.,-math.sin(rad));v=(0.,1.,0.)
    def P(x,y):return ctx.p(add3(root,add3(scale3(u,x*h),scale3(v,y*h))))
    def oval(x,y,rx,ry):return [P(x+rx*math.cos(t),y+ry*math.sin(t)) for t in
                                (math.tau*i/28 for i in range(28))]
    w=.153*fig.spec.face.eye_size; height=.119*fig.spec.face.eye_size
    openness=max(.12,min(1.20,1.-.61*max(0,e.lid)-.44*e.squint+.39*max(0,-e.lid)))
    upper=height*.78*openness; lower=height*(.61-.16*e.squint)
    cy=.012+height*(1-openness)*.21
    tilt=sign*(.025*e.brow_inner-.018*e.brow_outer)
    def rim(t):
        x=w*math.cos(t); sn=math.sin(t)
        return (x,cy+tilt*x/w+(lower if sn>0 else upper)*sn*(.72+.28*abs(sn)))
    # Broad soft tissue planes, without a hard circular eye socket.
    pt.flat([oval(0,.012,w*1.21,height*1.09)],mix(skin,'#636078',.27),smooth=True)
    brow_y=-height*.71-.025*e.brow_raise
    pt.flat([[P(-1.19*w,-.024),P(-.68*w,brow_y),P(0,brow_y-.024),P(.67*w,brow_y),P(1.17*w,-.019),
              P(.58*w,-.039),P(0,-.051),P(-.58*w,-.039)]],light(skin,.22),smooth=True)
    if blink:
        pt.flat([oval(0,.006,w*1.06,height*.78)],skin,smooth=True)
        pt.line([P(-w,cy),P(-w*.42,cy+.015),P(w*.37,cy+.015),P(w,cy)],shade(skin,.63),.015*h)
        return
    iris=fig.spec.palette.eyes
    aperture=[rim(math.tau*i/40) for i in range(40)]
    pt.region([[P(x,y) for x,y in aperture]],iris,outline=.011*h,smooth=True)
    pt.flat([[P(*rim(math.pi*i/20)) for i in range(21)]+[P(-w*.62,cy+tilt*(-.62)+lower*.24),P(0,cy+lower*.44),P(w*.62,cy+tilt*.62+lower*.24)]],light(iris,.35))
    pt.flat([[P(*rim(math.pi+math.pi*i/20)) for i in range(21)]+[P(w*.62,cy+tilt*.62-upper*.22),P(0,cy-upper*.28),P(-w*.62,cy-tilt*.62-upper*.22)]],shade(iris,.23))
    gx,gy=e.gaze
    x=w*.14*gx;y=cy+tilt*x/w-min(upper,lower)*.16*gy
    prx=w*min(.65,.56*e.pupil);pry=min(upper,lower)*(.30+.07*e.pupil)
    pt.flat([oval(x,y,prx,pry)],'#292638',smooth=True)
    pt.flat([oval(x-prx*.44,y-pry*.28,prx*.15,max(.004,pry*.42))],'#fff3d5')
    pt.line([P(*rim(math.pi+math.pi*i/16)) for i in range(17)],shade(skin,.59),.017*h,smooth=False,fixed=True)
    pt.line([P(-w*.92,cy+lower*.44),P(0,cy+lower*1.33),P(w*.92,cy+lower*.44)],shade(skin,.29),.008*h)


def face_parts(ctx, expressions):
    """Existing face channels, with coherent projected oral-arm layering."""
    out=[]
    for name,e in expressions.items():
        pt=ctx.new()
        for sign in (-1,1):_eye(ctx,pt,sign,e)
        if pt.els:
            key=eyes_part(name)
            out.append(Part(key,'head',54.2,pt.els,'Cephalopod eyes - '+name,key+'_vis',int(name=='neutral')))
    pt=ctx.new()
    for sign in (-1,1):_eye(ctx,pt,sign,expressions['neutral'],True)
    if pt.els:out.append(Part('face_blink','head',55.9,pt.els,'Blink','face_blink_vis',0))
    for name in TALKING:
        for vis in VISEMES:
            e=with_viseme(expressions[name],vis)
            axes=sorted(arm_axes(ctx.fig,e),key=lambda q:sum(ctx.view.depth(p) for p in q[2])/len(q[2]))
            front=ctx.new(); far=ctx.new()
            for pair,sign,axis in axes:
                # Keep the far outer arm behind the orbital crown.
                # Rear views retain protruding arms behind the torso.
                back = pair==0 and ctx.view.s*sign>.35
                _arm(ctx,far if back else front,pair,sign,axis)
            key=mouth_part(name,vis);default=int((name,vis)==('neutral','rest'))
            if far.els:
                out.append(Part(key+'_far','head',27. if ctx.view.c<-.15 else 49.2,far.els,
                                'Far oral arm - '+name+' '+vis,key+'_vis',default))
            if front.els:
                z=27. if ctx.view.c<-.15 else 53.7
                out.append(Part(key,'head',z,front.els,'Oral arms - '+name+' '+vis,key+'_vis',default))
    return out
