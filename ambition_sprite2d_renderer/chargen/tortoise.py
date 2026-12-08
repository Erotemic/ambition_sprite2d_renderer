"""Anthropomorphic tortoise: a beaked head and a dorsal, torso-bound shell.

All skin markings and scutes are projected from object-space surfaces. The
shell is one rigid anatomical part, not clothing and not a screen-space prop.
It remains attached to the trunk during walking, bending and turning. The
usual chargen face and grip channels drive this fictional tool-using species.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from .drawkit import Part, shaded_region, surface_line, surface_polyline
from .face import TALKING, VISEMES, eyes_part, mouth_part, with_viseme
from .geometry import hull, lerp, loft_region, wrap180, smoothstep
from .svgout import FINE, light, mix, shade


def _jaw_edge(alpha, smile=0., skew=0.):
    """The blunt keratin cutting edge, continuous across the face."""
    u = min(1., abs(alpha)/103.)
    return .675 + .068*u*u - .018*smile*u + .009*skew*alpha/103.


def head_parts(ctx):
    f = ctx.fig
    h, hd, skin = f.hh, f.head, ctx.skin
    pt = ctx.new()
    shaded_region(ctx, pt, hd, hd.top, hd.bottom, skin,
                  shade_frac=.23, shade_cap=.13*h, lit=True)
    # The upper jaw is a darker continuation of the blunt snout, with
    # keratin extending around the nostrils rather than a pale bird beak.
    beak = mix(skin, '#49443b', .39)
    def margin(a, y):
        u = abs(wrap180(a))/100.
        v = (y-f.crown)/h
        return min((v-(.28+.38*u**1.42+.012*math.cos(u*17.)))*h, (.80+.045*u-v)*h,
                   (1.-u)*h)
    pt.flat(loft_region(ctx.view, hd, f.fy(.25), f.fy(.85), margin), beak)
    # A darker, smaller nasal/jaw plane nested within the keratin. This
    # breaks the broad painted band without a separate protruding nose.
    def muzzle_plane(a,y):
        u=abs(wrap180(a))/76.; v=(y-f.crown)/h
        return min((v-(.36+.23*u*u))*h,(_jaw_edge(wrap180(a))-v)*h,(1.-u)*h)
    pt.flat(loft_region(ctx.view,hd,f.fy(.36),f.fy(.75),muzzle_plane),shade(beak,.13))
    def lower(a,y):
        aa=wrap180(a); u=abs(aa)/103.; v=(y-f.crown)/h
        return min((v-_jaw_edge(aa))*h,(.84+.035*u-v)*h,(1.-u)*h)
    pt.flat(loft_region(ctx.view,hd,f.fy(.67),f.fy(.88),lower),mix(beak,skin,.33))
    for sign in (-1.,1.):
        surface_polyline(ctx,pt,hd,[(sign*a,f.fy(v)) for a,v in ((4,.335),(19,.35),(37,.405),(51,.45))],light(beak,.19),.009*h)
        for j in range(6):
            a=sign*(8.+8.*j)
            surface_polyline(ctx,pt,hd,[(a,f.fy(.70)),(a+sign*2.,f.fy(.77)),(a+sign*3.,f.fy(.805))],shade(beak,.16),.005*h)
    age=f.spec.body.age
    # Pebbled scales: small irregular plates seated on the shared loft.
    # Keep the orbit, keratin and tangent silhouettes clear.
    for row, v in enumerate((.08,.16,.24,.32,.40,.48,.56,.64,.72,.80,.88,.95)):
        step=20. if row<3 else 17.
        count=round(360/step)
        for i in range(count):
            a=wrap180(-180.+i*360/count+(row%2)*step*.5+2.6*math.sin(i*2.7+row))
            u=abs(a)
            if (v>.23 and u<57) or (.24<v<.57 and 34<u<80) or (v>.50 and u<86):
                continue
            cy=v+.014*math.cos(i*2.3+row)
            width=(.40*step)*(1.+.10*math.sin(i*1.7+row))
            ht=.030 if row<3 else .033
            corners=[(a+width*x,cy+ht*y) for x,y in ((-.70,-.90),(.55,-1.),(1.,-.16),(.66,.80),(-.45,1.),(-1.,.10))]
            if not all(ctx.view.facing(alpha)>.19 and 0.<vv<1. for alpha,vv in corners):
                continue
            poly=[ctx.p(hd.point(alpha,f.fy(vv),.025)) for alpha,vv in corners]
            col=mix(skin,'#b5a779',.08+.075*math.cos(i*2.3+row))
            pt.flat([poly],shade(col,.17),smooth=False)
            inner=[ctx.p(hd.point(lerp(a,alpha,.87),f.fy(lerp(cy,vv,.83)),.035)) for alpha,vv in corners]
            pt.flat([inner],col,smooth=False)
    for sign in (-1.,1.):
        for path in (((43,.24),(58,.22),(78,.24),(94,.30)),
                     ((45,.52),(64,.55),(81,.53),(94,.47)),
                     ((83,.55),(99,.60),(114,.62)),
                     ((95,.69),(112,.74),(130,.76)),
                     ((89,.80),(106,.84),(129,.85))):
            surface_polyline(ctx,pt,hd,[(sign*a,f.fy(v)) for a,v in path],shade(skin,.19+.17*age),.009*h)
        a=sign*16.
        if ctx.view.facing(a)>.19:
            oval=[ctx.p(hd.point(a+4.4*math.cos(t),f.fy(.40+.026*math.sin(t)),.045))
                  for t in (math.tau*i/24 for i in range(24))]
            pt.flat([oval],shade(beak,.59),smooth=True)
            surface_polyline(ctx,pt,hd,[(a-3.,f.fy(.426)),(a,f.fy(.435)),(a+3.,f.fy(.426))],light(beak,.18),.006*h)
    return [Part('head','head',50.,pt.els,'Tortoise skull and keratin jaws')]


def neck_detail(ctx, pt, y0, y1):
    """Pale throat and flexible transverse creases on the neck loft.

    Called for both overlapping neck parts; clip to each part's own extent.
    """
    f, nk, skin = ctx.fig, ctx.fig.neck, ctx.skin
    span = nk.bottom-nk.top
    if y1 <= y0 or span <= 0.:
        return
    pt.flat(loft_region(ctx.view,nk,y0,y1,
                        lambda a,y:(70.-abs(wrap180(a)))*.10),mix(skin,'#c4b184',.37))
    for row in range(6):
        yy=nk.top+span*(.14+.14*row)
        for a in range(-160,161,20):
            if abs(a)<62: continue
            aa=a+(row%2)*8.
            poly=[(aa+da,yy+span*dy) for da,dy in ((-7,-.04),(5,-.045),(9,.0),(5,.045),(-6,.04),(-9,0))]
            if not all(y0<=y<=y1 and ctx.view.facing(b)>.23 for b,y in poly): continue
            pts=[ctx.p(nk.point(b,y,.035)) for b,y in poly]
            pt.flat([pts],shade(skin,.08+.04*math.sin(row+aa)),smooth=False)
    for i in range(5):
        y=nk.top+span*(.26+.145*i)
        pts=[(a,y+span*(.12*(abs(a)/85.)**1.4+.015*math.sin(a*.09+i))) for a in range(-85,86,5)]
        if all(y0 <= z <= y1 for _,z in pts):
            surface_polyline(ctx,pt,nk,pts,shade(skin,.22+.12*f.spec.body.age),FINE*.82)
            if max(z for _,z in pts)+span*.022 <= y1:
                surface_polyline(ctx,pt,nk,[(a,z+span*.022) for a,z in pts],light(skin,.13),FINE*.55)


def _eye(ctx, pt, sign, e, blink=False):
    f, h, skin = ctx.fig, ctx.fig.hh, ctx.skin
    a = sign*f.face['eye_alpha']
    if ctx.view.facing(a)<.23:
        return
    # Curved surface coordinates keep both eyelids seated on the skull.
    w=15.6*f.spec.face.eye_size
    height=.097*f.spec.face.eye_size
    def P(x,y):
        return ctx.p(f.head.point(a+w*x, f.fy(f.face['eye_f']+y), .065))
    def oval(x,y,rx,ry):
        return [P(x+rx*math.cos(t),y+ry*math.sin(t)) for t in
                (math.tau*i/32 for i in range(32))]
    op=max(.14,min(1.15,.98-.66*e.lid-.45*e.squint))
    top=height*.76*op
    bottom=height*.62*(1.-.24*e.squint)
    cy=.015*(1.-op)
    tilt=sign*.018*e.brow_inner
    def rim(t):
        x=math.cos(t); sn=math.sin(t)
        return x, cy+tilt*x+(bottom if sn>0 else top)*sn*(.74+.26*abs(sn))
    pt.flat([oval(0.,0.,1.19,height*1.12)],shade(skin,.28),smooth=True)
    pt.flat([oval(0.,.017,1.08,height*.95)],shade(skin,.13),smooth=True)
    pt.line([P(-1.12,-.014),P(-.68,-.092-.013*e.brow_raise),
             P(.12,-.112-.013*e.brow_raise),P(.86,-.058),P(1.1,-.01)],light(skin,.14),.012*h)
    if blink:
        pt.flat([oval(0.,.002,1.04,height*.79)],skin,smooth=True)
        pt.line([P(-1.,cy),P(-.36,cy+.018),P(.36,cy+.018),P(1.,cy)],shade(skin,.62),.016*h)
        return
    iris=mix(f.spec.palette.eyes,'#302d26',.62)
    pt.region([[P(*rim(math.tau*i/40)) for i in range(40)]],iris,outline=.012*h,smooth=True)
    gx,gy=e.gaze
    px=.17*gx
    py=cy+tilt*px-.12*min(top,bottom)*gy
    rx=min(.79,.60*e.pupil)
    ry=min(top,bottom)*.95
    pt.flat([oval(px,py,rx,ry)],'#191b19',smooth=True)
    pt.flat([oval(px-.14,py-.27*ry,.098,.25*ry)],'#d9dccb',smooth=True)
    pt.flat([oval(px+.17,py+.34*ry,.052,.12*ry)],'#887b59',smooth=True)
    pt.line([P(*rim(math.pi+math.pi*i/20)) for i in range(21)],shade(skin,.62),.016*h,smooth=False)
    pt.line([P(-.93,cy+bottom*.52),P(0.,cy+bottom*1.47),P(.93,cy+bottom*.52)],shade(skin,.31),.009*h)


def _mouth(ctx, pt, e):
    f=ctx.fig; h=f.hh; hd=f.head
    reach=92.+4.*e.wide-6.*e.round
    gap=max(0.,e.open)*.085
    def edge(a):
        return _jaw_edge(a, e.smile, e.skew)
    def margin(a,y):
        a=wrap180(a); u=abs(a)/reach; v=(y-f.crown)/h
        hi=edge(a)+gap*max(0.,1.-u*u)
        return min((v-edge(a))*h,(hi-v)*h,(reach-abs(a))*.10*h)
    if gap>.002:
        pt.flat(loft_region(ctx.view,hd,f.fy(.63),f.fy(.87),margin),'#302722')
    points=[(-reach+2.*reach*i/40,f.fy(edge(-reach+2.*reach*i/40))) for i in range(41)]
    for run in surface_line(ctx,hd,points,out=.07,thresh=.08):
        pt.line(run,shade(ctx.skin,.76),.016*h,smooth=False)


def face_parts(ctx, expressions):
    parts=[]
    for name,e in expressions.items():
        pt=ctx.new()
        for sign in (-1.,1.):
            _eye(ctx,pt,sign,e)
        key=eyes_part(name)
        if pt.els:
            parts.append(Part(key,'head',54.,pt.els,'Tortoise eyes - '+name,key+'_vis',int(name=='neutral')))
    pt=ctx.new()
    for sign in (-1.,1.):
        _eye(ctx,pt,sign,expressions['neutral'],blink=True)
    if pt.els:
        parts.append(Part('face_blink','head',55.9,pt.els,'Blink','face_blink_vis',0))
    for name in TALKING:
        for vis in VISEMES:
            pt=ctx.new()
            _mouth(ctx,pt,with_viseme(expressions[name],vis))
            key=mouth_part(name,vis)
            if pt.els:
                parts.append(Part(key,'head',53.7,pt.els,'Beak - '+name+' '+vis,key+'_vis',int((name,vis)==('neutral','rest'))))
    return parts


@dataclass(frozen=True)
class Carapace:
    """Rear half of an ellipsoid in body cm, with a thick forward lip.

    ``phi`` is measured from the dorsal meridian; ``v`` is normalized
    vertical height. The same tessellation is reused in every direction.
    """
    rx: float
    ry: float
    rz: float
    cy: float
    z0: float
    lip: float

    @classmethod
    def fit(cls, fig):
        # Proportions follow the actual torso, rather than a fixed-size shell.
        upper=fig.torso.section(fig.y_sh+.17*fig.T)
        middle=fig.torso.section(fig.y_waist)
        top=fig.y_sh-.16*fig.T
        bottom=fig.y_hip+.24*fig.T
        return cls(max(upper.rx,middle.rx)*1.40,(bottom-top)/2,
                   max(upper.rzb,middle.rzb)*2.45,(top+bottom)/2,
                   min(upper.cz,middle.cz)-.54*middle.rzb,3.2*fig.k)

    def point(self, phi, v, offset=0.):
        rad=math.radians(phi)
        r=math.sqrt(max(0.,1.-v*v))
        return (self.rx*r*math.sin(rad), self.cy+self.ry*v,
                self.z0-self.rz*r*math.cos(rad)+offset)

    def facing_limit(self, view):
        return math.degrees(math.atan2(-view.c*self.rx, abs(view.s)*self.rz))


def _clip(poly, limit):
    """Clip a scute in its surface chart at the tangent meridian."""
    result=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        ina,inb=a[0]<=limit,b[0]<=limit
        if ina: result.append(a)
        if ina!=inb:
            t=(limit-a[0])/(b[0]-a[0])
            result.append((limit,lerp(a[1],b[1],t)))
    return result


def _curve(shell,ctx,points,closed=False,offset=0.):
    result=[]
    for a,b in zip(points,points[1:]+points[:1] if closed else points[1:]):
        n=max(2,math.ceil(abs(b[0]-a[0])/4),math.ceil(abs(b[1]-a[1])*20))
        result.extend(ctx.p(shell.point(lerp(a[0],b[0],i/n),lerp(a[1],b[1],i/n),offset)) for i in range(n))
    if not closed: result.append(ctx.p(shell.point(*points[-1],offset)))
    return result


def _seam(shell,ctx,pt,points,limit,col,width):
    for a,b in zip(points,points[1:]):
        if a[0]>limit and b[0]>limit:continue
        if (a[0]>limit)!=(b[0]>limit):
            q=(limit,lerp(a[1],b[1],(limit-a[0])/(b[0]-a[0])))
            a,b=(q,b) if a[0]>limit else (a,q)
        pt.line(_curve(shell,ctx,[a,b]),col,width,smooth=False)


def scutes():
    """Five broad hexagonal vertebrals, costals and a marginal ring.

    Shared mid-edge vertices form interlocking plates. The side rows are
    staggered vertically, instead of a rectangular grid painted on a dome.
    """
    rows=(-1.,-.69,-.29,.14,.57,1.)
    outer_rows=(-1.,-.76,-.39,.035,.47,1.)
    spine=(18.,21.,19.,20.,19.,17.)
    outer=(64.,69.,65.,70.,65.,64.)
    for j,(v,w) in enumerate(zip(rows,rows[1:])):
        a,b=spine[j:j+2]; c,d=outer[j:j+2]
        vo,wo=outer_rows[j:j+2]
        mid=(v+w)*.5; mo=(vo+wo)*.5
        wide=max(a,b)+13.; edge=(c+d)*.5-5.
        yield 0,j,[(-a,v),(a,v),(wide,mid),(b,w),(-b,w),(-wide,mid)]
        for sign in (-1.,1.):
            yield 1,j,[(sign*a,v),(sign*c,vo),(sign*edge,mo),
                       (sign*d,wo),(sign*b,w),(sign*wide,mid)]
            yield 2,2*j,[(sign*c,vo),(sign*90.,vo),(sign*90.,mo),(sign*edge,mo)]
            yield 2,2*j+1,[(sign*edge,mo),(sign*90.,mo),(sign*90.,wo),(sign*d,wo)]


def carapace_parts(ctx):
    f=ctx.fig; shell=Carapace.fit(f); pt=ctx.new()
    # Natural brown/olive keratin, independent of the outfit palette.
    base=mix('#725132',ctx.skin,.18)
    dark=shade(base,.54)
    limit=shell.facing_limit(ctx.view)
    vs=[math.sin(-math.pi/2+math.pi*i/64) for i in range(65)]
    # Convex silhouette including the front lip. The shell never floats
    # outside its support surface, including in the exactly side-on view.
    silhouette=hull(ctx.p(shell.point(a,v,offset)) for v in vs
                    for a in (-90.,90.,limit) for offset in (0.,shell.lip))
    pt.region([silhouette],shade(base,.28))
    if limit>-89.99:
        dome=[ctx.p(shell.point(limit,v)) for v in vs]+[ctx.p(shell.point(-90.,v)) for v in reversed(vs)]
        pt.flat([dome],base)
        for band,row,poly in scutes():
            visible=_clip(poly,limit)
            if len(visible)<3:continue
            # Warmer upper scutes and darker sides/lower plates.
            mean=sum(v for _,v in poly)/len(poly)
            phi=sum(a for a,_ in poly)/len(poly)
            tone=.17*(1.-mean)-.12*band+.060*math.cos(row*2.2)+.075*math.cos(math.radians(phi+25.))
            col=light(base,tone) if tone>=0 else shade(base,-tone)
            pt.flat([_curve(shell,ctx,visible,True)],col)
            center=(sum(a for a,_ in poly)/len(poly),mean)
            for t,mix_amount in ((.87,.065),(.69,.13),(.49,.19),(.30,.23)):
                inset=[(lerp(center[0],a,t),lerp(center[1],v,t)) for a,v in poly]
                visible_inset=_clip(inset,limit)
                if len(visible_inset)>=3:
                    pt.flat([_curve(shell,ctx,visible_inset,True)],light(col,mix_amount))
                    # One growth contour, clipped to the same curved surface.
                    if t in (.87,.49):
                        _seam(shell,ctx,pt,inset+inset[:1],limit,shade(col,.20),FINE*.64)
            _seam(shell,ctx,pt,poly+poly[:1],limit,dark,FINE*1.3)
        # A narrow shadow band along the tangent gives the dome thickness.
        if limit>-83.:
            strip=[ctx.p(shell.point(limit,v)) for v in vs]+[ctx.p(shell.point(limit-7.,v)) for v in reversed(vs)]
            pt.flat([strip],shade(base,.29),opacity=.45)
    # Thick rim, visible in front and side; from behind it is hidden by the
    # dorsal dome except at the natural outline.
    for a in (-90.,90.):
        if ctx.view.c<0 and ctx.view.depth((math.sin(math.radians(a)),0.,0.))<.05:continue
        rim=[ctx.p(shell.point(a,v)) for v in vs]
        lip=[ctx.p(shell.point(a,v,shell.lip)) for v in vs]
        pt.flat([rim+lip[::-1]],light(base,.16))
        pt.line(rim,dark,FINE*1.4,smooth=False)
        pt.line(lip,light(base,.35),FINE*1.1,smooth=False)
    # The rigid dorsal shell belongs to the trunk, and is not a limb depth
    # group. It is below the body front, above clothing when viewed from
    # behind; near arms still use the shared animated depth sorter.
    z=38.0 if ctx.view.c<-.25 else 1.0
    return [Part('tortoise_carapace','torso',z,pt.els,'Dorsal carapace',depth_layer='fixed')]


def elder_posture(fig, clips):
    """Age-dependent stoop for ordinary upright social and walking rows.

    Keep the foot targets, body root, timing and all contact cues unchanged.
    Combat, falling and other specialized poses retain their authored angles.
    The head counter-rotates to keep the gaze level.
    """
    from dataclasses import replace
    amount=8.*smoothstep(.35,1.,fig.spec.body.age)
    upright={"idle","idle_back","walk","walk_away","walk_toward","talk","interact","wave","happy","walk_stop"}
    return {name: replace(clip, keys=[(t,replace(pose,lean=pose.lean+amount,
                      head=(pose.head[0]-.65*amount,pose.head[1]))) for t,pose in clip.keys])
            if name in upright and amount else clip for name,clip in clips.items()}
