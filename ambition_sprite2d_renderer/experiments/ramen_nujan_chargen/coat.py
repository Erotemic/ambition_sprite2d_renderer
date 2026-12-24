"""His coat: a long indigo achkan with the night sky at its hem.

The native closed coat gives the shell, the sleeves and the two hanging
panels. This module paints what is his on those same surfaces: the piped
front edge and its carrot buttons, a scallion-green sash with a hanging end,
the green lining where the skirt opens, turned-back cuffs, and a sky that
darkens toward a gold hem, with a constellation across it.
"""
from dataclasses import replace
import math

from ...chargen.drawkit import FINE, shaded_region, surface_polyline
from ...chargen.garment import outer_shell
from ...chargen.geometry import lerp, loft_region, wrap180
from ...chargen.svgout import INK, mix, shade, light
from ...chargen.wear import outer_lower_loft, outer_sleeve_profile
from ...chargen.drape import hanging_loft, panel_margin

COAT='#33459c'
DUSK='#29357f'
NIGHT='#1f2660'
PIPE='#e8b64c'
GOLD='#ffd87a'
SASH='#6fae4e'
LINING='#8cc45e'
CARROT='#f28634'
#: Where the skirt opens, in degrees round him from the middle of his front.
OPENING=14.
#: The constellation on the skirt: (degrees round him, height from the waist,
#: 0, to the hem, 1, and size). A pair of numbers names two joined stars.
STARS=((-104.,.52,.8),(-80.,.72,1.),(-56.,.50,1.3),(-34.,.68,.8),(-14.,.56,1.),
       (40.,.60,1.),(66.,.74,.8),(92.,.54,1.2),(126.,.70,.8),(156.,.56,1.),(-172.,.72,1.2),(-140.,.60,.8))
LINES=((0,1),(1,2),(2,3),(3,4),(5,6),(6,7),(7,8),(9,10),(10,11))
DUST=((-92.,.86),(-68.,.62),(-46.,.82),(-22.,.80),(52.,.84),(80.,.64),(110.,.84),(140.,.84),(170.,.86),(-156.,.84),(-122.,.80))


def _star(ctx,pt,shell,a,y,r,color=GOLD):
    if ctx.view.facing(a)<.14:
        return
    x0,y0=ctx.p(shell.point(a,y,.3*ctx.fig.k))
    squeeze=max(.45,ctx.view.facing(a))
    pt.flat([[(x0+squeeze*rr*math.cos(math.pi*i/4.),y0+rr*math.sin(math.pi*i/4.))
              for i,rr in enumerate([r,r*.36]*4)]],color)


def tailor(ctx,parts):
    fig=ctx.fig; k=fig.k; T=fig.T
    upper=outer_shell(ctx); lower=hanging_loft(fig,outer_lower_loft(ctx,base=upper))
    hem=ctx.plan['outer_hem']; waist=fig.y_belt; top=fig.torso.top
    y_at=lambda t:lerp(waist,hem,t)
    sash=(waist-.075*T,waist+.045*T)

    def edge(pt,shell,y0,y1):
        """The front edge: a gold pipe, and the closing seam beside it."""
        surface_polyline(ctx,pt,shell,[(OPENING,y0),(OPENING,y1)],INK,FINE*2.1)
        surface_polyline(ctx,pt,shell,[(OPENING,y0),(OPENING,y1)],PIPE,FINE*1.3)

    out=[]
    for p in parts:
        if p.name=='torso__outer':
            bottom=min(waist+.05*T,upper.bottom)
            pt=ctx.new()
            shaded_region(ctx,pt,upper,top,bottom,COAT,None,shade_frac=.20,lit=True)
            edge(pt,upper,top+.02*T,sash[0])
            for i in range(4):
                y=lerp(fig.y_sh+.10*T,sash[0]-.05*T,i/3.)
                if ctx.view.facing(OPENING-7.)>.05:
                    q=ctx.p(upper.point(OPENING-7.,y,.3*k))
                    pt.dot(q,1.35*k,INK); pt.dot(q,1.0*k,CARROT)
                    pt.dot((q[0]+.25*k,q[1]-.3*k),.34*k,light(CARROT,.55))
            # The sash, wound twice.
            shell=upper.shell(.75*k)
            pt.region(loft_region(ctx.view,shell,*sash),SASH)
            pt.flat(loft_region(ctx.view,shell,lerp(*sash,.62),sash[1]-.004*T),shade(SASH,.16))
            for u,color in ((.30,shade(SASH,.42)),(.58,shade(SASH,.42)),(.10,PIPE)):
                surface_polyline(ctx,pt,shell,[(a,lerp(*sash,u)+.008*T*math.sin(math.radians(a*2.)))
                                               for a in range(-180,181,15)],color,FINE*(1.1 if color==PIPE else .8))
            out.append(replace(p,els=pt.els))
        elif p.name.startswith('outer_drape_'):
            is_front='front' in p.name
            margin=panel_margin(is_front)
            band=y_at(.945)
            pt=ctx.new()
            pt.region(loft_region(ctx.view,lower,waist,hem,margin,solid=True),PIPE)
            base=len(pt.els)
            for y,color in ((waist,COAT),(y_at(.52),DUSK),(y_at(.76),NIGHT)):
                pt.flat(loft_region(ctx.view,lower,y,band,margin,solid=True),color)
            # A soft join between the bands: long points of the darker cloth.
            for y,color,step in ((y_at(.52),DUSK,18),(y_at(.76),NIGHT,14)):
                for c in range(-180,180,step):
                    points=((c-step*.5,y+.004*T),(c,y-.035*T),(c+step*.5,y+.004*T))
                    if all(margin(a,b)>0. and ctx.view.facing(a)>.04 for a,b in points):
                        pt.flat([[ctx.p(lower.point(a,b,.02*k)) for a,b in points]],color)
            # Long folds under the sash.
            for c,w,reach in ((-62.,5.,.80),(-24.,4.,.66),(46.,5.,.74),(98.,5.,.8),(150.,5.,.7),(-150.,5.,.8),(-106.,5.,.72)):
                if min(margin(c-w,waist),margin(c+w,waist))>0. and ctx.view.facing(c)>.2:
                    fold=[(c-.3*w,y_at(.06)),(c+w*.6,y_at(reach*.6)),(c+.2*w,y_at(reach)),(c-w*.7,y_at(reach*.6))]
                    pt.flat([[ctx.p(lower.point(a,y,.04*k)) for a,y in fold]],shade(COAT,.20),opacity=.55,smooth=True)
            if is_front:
                slit=y_at(.10)
                wide=lambda y:9.*((y-slit)/(hem-slit))**.8 if y>slit else 0.
                pt.region(loft_region(ctx.view,lower.shell(.1*k),slit,band,
                    lambda a,y:min((wide(y)-abs(wrap180(a-OPENING)))*.2,y-slit)),LINING,outline=FINE)
                for sign in (-1.,1.):
                    surface_polyline(ctx,pt,lower,[(OPENING+sign*wide(y_at(t)),y_at(t)) for t in (.1,.2,.4,.6,.8,.945)],PIPE,FINE*1.2)
            shown=lambda a:margin(a,hem)>0. and ctx.view.facing(a)>.14 and (not is_front or abs(wrap180(a-OPENING))>11.)
            for i,j in LINES:
                (a,t,_),(b,u,_)=STARS[i],STARS[j]
                if shown(a) and shown(b):
                    surface_polyline(ctx,pt,lower,[(a,y_at(t)),(a+wrap180(b-a),y_at(u))],mix(DUSK,GOLD,.60),FINE*.75)
            for a,t in DUST:
                if shown(a):
                    pt.dot(ctx.p(lower.point(a,y_at(t),.3*k)),.34*k,mix(NIGHT,GOLD,.72))
            for a,t,size in STARS:
                if shown(a):
                    _star(ctx,pt,lower,a,y_at(t),2.3*size*k)
            surface_polyline(ctx,pt,lower,[(a,band) for a in ((-140.,0.,140.) if is_front else (40.,180.,320.))],INK,FINE)
            if is_front:
                # The sash's loose end, over his left hip.
                y0,y1=waist,y_at(.44); c=OPENING+20.
                if ctx.view.facing(c)>.1:
                    shell=lower.shell(.6*k)
                    tail=[(c-5.,y0),(c+6.,y0),(c+8.,y1-.02*T),(c+1.,y1+.02*T),(c-6.,y1-.01*T)]
                    pt.region([[ctx.p(shell.point(a,y)) for a,y in tail]],SASH,outline=FINE*1.5)
                    pt.flat([[ctx.p(shell.point(a,y)) for a,y in ((c-5.,y0),(c-1.5,y0),(c-2.,y1),(c-6.,y1-.01*T))]],shade(SASH,.18))
                    surface_polyline(ctx,pt,shell,[(c-6.,y1-.045*T),(c+7.6,y1-.05*T)],PIPE,FINE*1.2)
            out.append(replace(p,els=pt.els))
        elif p.name in ('near_arm_l__outer','far_arm_l__outer'):
            pt=ctx.new(); pt.els=list(p.els)
            profile=outer_sleeve_profile(ctx,'right' if p.name.startswith('near') else 'left',False).shell(.35*k,.45*k)
            cuff=profile.outline(ctx.view,.77,1.,round_a=False,round_b=False)
            pt.region([cuff.polygon],SASH)
            pt.line(cuff.start_cap,PIPE,FINE*1.9,smooth=False)
            out.append(replace(p,els=pt.els))
        else:
            out.append(p)
    return out
