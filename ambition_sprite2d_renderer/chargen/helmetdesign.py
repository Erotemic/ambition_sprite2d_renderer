"""Rigid human helmet families, projected from the same head-space geometry.

The fitting envelope comes from headwear.crown (scalp + authored hair swaps).
Each helmet then has a material-specific profile, hem, and hardware. All
geometry is authored in crown-to-chin fractions, never per-facing drawings.
The great helm intentionally conceals the face; other cuts keep the eyes open.
"""
from __future__ import annotations

import math

from . import headwear
from .geometry import RingKey, gauss, hull, lerp, smoothstep, wrap180
from .hairdesign import HairLoft
from .svgout import light, mix, shade

from .spec import HELMET_VARIANTS as VARIANTS

GA_OPEN = ('authority_patrol_helmet', 'authority_enforcement_helmet', 'authority_ops_helmet')
GA_CLOSED = 'authority_suppression_helmet'
GA = (*GA_OPEN, GA_CLOSED)


def hem(fig, kind, alpha):
    """Lower edge of the solid shell; not the outer edge of a separate brim."""
    a = abs(wrap180(alpha))
    brow = fig.face['brow_f']
    front = min(.255, brow-.125)
    if kind == 'sallet':
        return front + (.69-front)*smoothstep(47.,168.,a) - .035*gauss(a,89.,17.)
    if kind == 'hard_hat':
        return min(.27, brow-.125) + .045*smoothstep(40.,160.,a)
    if kind == 'kettle_helm':
        return min(.235, brow-.145) + .045*smoothstep(60.,160.,a)
    if kind == 'great_helm':
        # A separate enclosing barrel, with a slightly lower rear rim.
        return 1.035 + .045*smoothstep(80.,170.,a)
    if kind == GA_CLOSED:
        # Lower jaw and nape seal. Keep the chin within the rigid shell.
        return 1.035 + .025*smoothstep(60.,160.,a)
    if kind in GA_OPEN:
        # Arched brow, cheek protection and a swept nape.
        return front + .055 + .46*smoothstep(43.,92.,a) - .105*smoothstep(112.,170.,a)
    if kind == 'authority_helmet':
        # Armored temples and a cheek plate well outside the eyes; the brow
        # remains open. The panel flows into the nape rather than a chin strap.
        return front + .48*smoothstep(53.,91.,a) - .16*smoothstep(110.,168.,a)
    raise ValueError(kind)


def crown(fig, kind, cuts):
    """Smooth rigid shell enclosing the shared fitted hair envelope."""
    hh=fig.hh
    base=headwear.crown(fig,'helmet',cuts)
    f0=(base.top-fig.crown)/hh
    rise, shoulder, end, taper, power = {
        'sallet': (.025,.34,.76,.015,2.05),
        'hard_hat': (.035,.25,.37,.035,2.12),
        'kettle_helm': (.015,.24,.36,.015,2.02),
        'great_helm': (.025,.03,1.12,.045,3.45),
        'authority_helmet': (.032,.30,.79,.035,2.8),
        **{k:(.042,.26,.84,.06,2.45) for k in GA_OPEN},
        GA_CLOSED: (.035,.24,1.10,.075,2.8),
    }[kind]
    top=f0-rise
    center=base.keys[0].cz
    def profile(f):
        u=max(0.,min(1.,(f-top)/(shoulder-top)))
        # Flat-ish beveled top for the great helm; the other profiles are
        # rounded or mildly pointed, with no sudden ring discontinuities.
        if kind=='great_helm':
            radius=math.sqrt(max(0.,1.-(1.-u)**3.8))
        elif kind=='kettle_helm':
            radius=math.sqrt(max(0.,u*(2.-u)))*(1.-.06*(1.-u))
        else:
            radius=math.sqrt(max(0.,u*(2.-u)))
        return radius*(1.-taper*smoothstep(shoulder,end,f))
    max_hem=max(hem(fig,kind,a) for a in range(0,181,5))
    fit=[(k,profile((k.y-fig.crown)/hh)) for k in base.keys
         if k.y<=fig.fy(max_hem+.015)]
    # Fit the base envelope, not just the underlying skull. Increase the
    # entire smooth section, never imprint individual hair bumps on metal.
    rx=max(k.rx/max(.001,r) for k,r in fit)
    rf=max((k.rzf+k.cz-center)/max(.001,r) for k,r in fit)
    rb=max((k.rzb+center-k.cz)/max(.001,r) for k,r in fit)
    if kind in ('great_helm',GA_CLOSED):
        # The face projects farther than the skull (nose and chin). Reserve
        # room for both, including the eye slit, instead of clipping a tube
        # through the face. Use a square-ish section with softened corners.
        for i in range(41):
            f=lerp(.20,1.,i/40.)
            r=profile(f)
            for _,p in fig.head.ring(fig.fy(f)):
                rx=max(rx,(abs(p[0])+.045*hh)/r)
                rf=max(rf,(p[2]-center+.045*hh)/r)
                rb=max(rb,(center-p[2]+.045*hh)/r)
    elif kind=='authority_helmet' or kind in GA_OPEN:
        rx*=1.015 if kind=='authority_helmet' else 1.045
        if kind in GA_OPEN:
            rf*=1.045; rb*=1.025
    levels = sorted([top, shoulder, end] + [lerp(top,end,i/46.)
                    for i in range(1,46) if abs(lerp(top,end,i/46.)-shoulder)>1e-7])
    def relief(a,y):
        f=(y-fig.crown)/hh
        aa=abs(wrap180(a))
        if kind=='sallet':
            # Sweep the rear tail away from the neck; do not make the front
            # and sides equally large just to accommodate this feature.
            return hh*.17*smoothstep(.39,.70,f)*smoothstep(98.,175.,aa)
        if kind=='hard_hat':
            # Molded longitudinal ridge across crown (front and back), fades
            # into the smooth bowl at the brim rather than a painted stripe.
            return hh*.038*(gauss(aa,0.,10.)+gauss(aa,180.,10.))*smoothstep(top,top+.07,f)*(1.-smoothstep(.15,.30,f))
        if kind=='kettle_helm':
            return hh*.019*gauss(aa,90.,8.)*gauss(f,.10,.19)*smoothstep(top,top+.06,f)
        if kind=='authority_helmet' or kind in GA:
            return hh*.028*gauss(aa,95.,26.)*gauss(f,.52,.18)
        return 0.
    keys=[]
    for f in sorted(levels):
        r=profile(f)
        # The sallet has a swept back rather than an enormous cylindrical
        # tail; the sci-fi helmet's plates follow a more angular section.
        x,zf,zb=rx*r,rf*r,rb*r
        if kind==GA_CLOSED and f>.58:
            # Taper the jaw and nape into the neck. Preserve the fitted
            # upper dome and expand each lower section only as needed to
            # clear the actual face, including the nose and chin.
            taper_jaw=smoothstep(.58,1.06,f)
            x*=1.-.28*taper_jaw; zf*=1.-.15*taper_jaw; zb*=1.-.26*taper_jaw
            if f<=1.06:
                cloud=[p for _,p in fig.head.ring(fig.fy(min(f,1.)))]
                scale=max(1.,max(((abs(p[0])+.026*hh)/x)**power+
                                 ((abs(p[2]-center)+.026*hh)/(zf if p[2]>=center else zb))**power
                                 for p in cloud)**(1./power))
                x*=scale; zf*=scale; zb*=scale
        keys.append(RingKey(fig.fy(f),x,zf,zb,0.,center,power))
    return HairLoft(keys,[relief],shape_preserving=True)


def _brim(ctx,pt,lf,kind,color):
    """One continuous flanged brim. Render the flange before the bowl."""
    fig=ctx.fig
    hh=fig.hh
    outer=[];under=[]
    for a in range(-180,180,5):
        f=hem(fig,kind,a)-.008
        front=max(0.,math.cos(math.radians(a)))
        if kind=='hard_hat':
            length=.065+.15*front**2
            dip=.014+.008*front
        else:
            length=.225+.055*front
            dip=.052+.013*front
        x,y,z=lf.point(a,fig.fy(f),length*hh)
        outer.append((x,y+dip*hh,z))
        under.append((x,y+(dip+.025)*hh,z))
    pt.region([hull(ctx.p(q) for q in outer+under)],shade(color,.31),outline=.30,smooth=True)
    pt.region([hull(ctx.p(q) for q in outer)],color,outline=.24,smooth=True)
    # Only the near edge of the flange shows a lit rolled/molded lip.
    run=[]
    for a in range(-180,181,5):
        if ctx.view.facing(a)>.12:
            run.append(ctx.p(outer[((a+180)//5)%len(outer)]))
        elif run:
            pt.line(run,light(color,.23),.015*hh,fixed=True);run=[]
    if run:pt.line(run,light(color,.23),.015*hh,fixed=True)


def _surface_disc(ctx,pt,lf,a,f,angular,height,color):
    if ctx.view.facing(a)<.20:return
    fig=ctx.fig
    pts=[ctx.p(lf.point(a+angular*math.cos(t),fig.fy(f+height*math.sin(t)),.045))
         for t in (2*math.pi*i/20 for i in range(20))]
    pt.flat([pts],color,smooth=True)


def paint(ctx,pt,kind,color,cuts):
    fig=ctx.fig;hh=fig.hh
    lf=crown(fig,kind,cuts)
    def f(y):return (y-fig.crown)/hh
    def d(a,y):return hem(fig,kind,a)-f(y)
    def ang(a):return wrap180(a+ctx.view.yaw)
    def region(m):return headwear._region(ctx,lf,m)
    def line(points,tint,width):headwear._seam(ctx,pt,lf,points,tint,width*hh)
    def rim_line(dist,tint,width):
        line([(a,fig.fy(hem(fig,kind,a)-dist)) for a in range(-180,181,5)],tint,width)
    if kind in ('hard_hat','kettle_helm'):
        _brim(ctx,pt,lf,kind,color)
    pt.region(region(d),color,outline=.37)
    def shadow(a,y):
        return min(d(a,y),(-32.-16.*gauss(f(y),.0,.23)-ang(a))/90.)
    pt.flat(region(shadow),shade(color,.26 if kind!='hard_hat' else .19))
    # Material reflection, bounded to the shell above the edge. Narrower on
    # forged metal, broader/more subdued on molded plastic.
    def shine(a,y):
        u=(f(y)-f(lf.top))/(max(.23,.32 if kind!='great_helm' else .78)-f(lf.top))
        width=(21. if kind!='hard_hat' else 29.)*math.sqrt(max(0.,1.-((u-.47)/.46)**2))
        return min(d(a,y)-.065,(width-abs(ang(a)-35.))/90.,u-.025,.94-u)
    pt.flat(region(shine),light(color,.26 if kind!='hard_hat' else .17))
    trim=.051 if kind!='great_helm' else .066
    pt.flat(region(lambda a,y:min(d(a,y),trim-d(a,y))),shade(color,.30))
    rim_line(trim,shade(color,.40),.010)
    rim_line(trim*.55,light(color,.22),.010)

    if kind=='sallet':
        # Riveted rim and curved panel seams. The swept neck guard and open
        # face are the important silhouette.
        for a in (-150.,-75.,0.,75.,150.):
            _surface_disc(ctx,pt,lf,a,hem(fig,kind,a)-.083,2.6,.014,shade(color,.48))
            _surface_disc(ctx,pt,lf,a,hem(fig,kind,a)-.083,1.45,.008,light(color,.36))
        for a0 in (-100.,100.):
            line([(a0+math.copysign(35.,a0)*u,fig.fy(lerp(.27,hem(fig,kind,a0+math.copysign(35.,a0))-.095,u))) for u in (0.,.25,.5,.75,1.)],shade(color,.17),.012)
    elif kind=='hard_hat':
        # Long molded ribs, no metal rivets or chinstrap.
        for a0 in (-156.,-24.,24.,156.):
            pts=[(a0,fig.fy(lerp(f(lf.top)+.07,.19,u))) for u in (0.,.2,.4,.6,.8,1.)]
            line(pts,shade(color,.23),.010)
            line([(a+2.5,y) for a,y in pts],light(color,.24),.009)
        # Recessed suspension/ear-muff slots on the sidewall.
        pt.flat(region(lambda a,y:min(d(a,y)-.025,.085-d(a,y),(8.-abs(abs(wrap180(a))-91.))/90.)),shade(color,.45))
    elif kind=='kettle_helm':
        # Raised riveted brow band and a simple forged medial seam.
        pt.flat(region(lambda a,y:min(d(a,y)-.055,.118-d(a,y))),mix(color,shade(color,.23),.6))
        rim_line(.118,shade(color,.32),.011)
        for a in range(-180,180,30):
            _surface_disc(ctx,pt,lf,a,hem(fig,kind,a)-.086,2.5,.013,shade(color,.47))
            _surface_disc(ctx,pt,lf,a,hem(fig,kind,a)-.086,1.4,.008,light(color,.33))
    elif kind=='great_helm':
        # A deliberately closed face: a recessed horizontal vision slit,
        # central reinforcing bar, and a small array of punched breath holes.
        eye=fig.face['eye_f']
        def slot(a,y):
            return min((75.-abs(wrap180(a)))/90.,.029-abs(f(y)-eye),d(a,y))
        pt.flat(region(lambda a,y:min((78.-abs(wrap180(a)))/90.,.050-abs(f(y)-eye))),shade(color,.40))
        pt.flat(region(slot),'#171a1c')
        pt.flat(region(lambda a,y:min(5.-abs(wrap180(a)),.052-abs(f(y)-eye))),color)
        line([(a,fig.fy(eye+.041)) for a in range(-73,74,5)],light(color,.31),.012)
        for sign in (-1.,1.):
            for z in (.65,.72,.79):
                for a in (16.,31.,46.):
                    _surface_disc(ctx,pt,lf,sign*a,z,2.3,.013,'#24282a')
        for a in range(-180,180,45):
            for z in (.22,.94):
                _surface_disc(ctx,pt,lf,a,z,2.1,.012,shade(color,.45))
                _surface_disc(ctx,pt,lf,a,z,1.2,.007,light(color,.35))
        rim_line(.12,shade(color,.18),.011)
    elif kind in GA:
        _authority_details(ctx,pt,lf,kind,color,d)
    else:
        # Original sci-fi open-face helmet. Broad plate divisions, inset
        # earpieces and colored trim, not insignia baked into the geometry.
        accent=fig.spec.outfit.accent_color
        dark=mix(shade(color,.5),'#26323b',.43)
        def side_panel(a,y):
            aa=abs(wrap180(a));lo=lerp(.20,.34,smoothstep(65.,132.,aa))
            return min(d(a,y)-.045,(aa-65.)/90.,(151.-aa)/90.,f(y)-lo)
        pt.flat(region(side_panel),dark)
        pt.flat(region(lambda a,y:min(side_panel(a,y),.085-(d(a,y)-.045))),accent)
        for a in (-101.,101.):
            _surface_disc(ctx,pt,lf,a,.47,14.,.117,shade(color,.35))
            _surface_disc(ctx,pt,lf,a,.47,11.5,.095,color)
            _surface_disc(ctx,pt,lf,a,.47,6.5,.054,dark)
            _surface_disc(ctx,pt,lf,a,.47,3.1,.024,accent)
        def crest(a,y):
            return min((13.-abs(wrap180(a)))/90.,d(a,y)-.065,f(y)-f(lf.top)-.045)
        pt.flat(region(crest),accent)


def _authority_details(ctx, pt, lf, kind, color, shell_margin):
    """Issued Gate Authority helmet family. All panels use head-space angles."""
    from .drawkit import surface_line
    fig=ctx.fig; hh=fig.hh
    gold='#d8b465'; hi='#f6daa0'; dark='#1c2334'; steel='#68788c'
    def f(y): return (y-fig.crown)/hh
    def region(m, surface=lf): return headwear._region(ctx,surface,m)
    def stroke(surface, points, tint, width):
        headwear._seam(ctx,pt,surface,[(a,fig.fy(y)) for a,y in points],tint,width*hh)
    def panel(a0,w,top,bottom,tint,surface=lf,clip=True):
        def margin(a,y):
            u=(f(y)-top)/(bottom-top)
            m=min(u,1.-u,(w-abs(wrap180(a-a0)))/90.,
                  (w-abs(wrap180(a-a0)))/90.+min(u,1.-u)-.055)
            return min(shell_margin(a,y),m) if clip else m
        pt.flat(region(margin,surface),tint)
    # A narrow central crown stripe follows the arch rather than a broad
    # painted wedge. The ring seal remains visible at gameplay scale.
    pt.flat(region(lambda a,y:min(shell_margin(a,y)-.052,
             (5.5-abs(wrap180(a)))/90.,.18-f(y),f(y)-f(lf.top)-.03)),gold)
    for a0 in (-62.,62.):
        stroke(lf,[(a0,lerp(.02,.23,i/9)) for i in range(10)],shade(color,.35),.012)
    # Raised brow and rolled rim. At the temples the trim joins the modules.
    pt.flat(region(lambda a,y:min(shell_margin(a,y)-.012,.073-shell_margin(a,y),
                  (85.-abs(wrap180(a)))/90.)),steel if kind in GA_OPEN else dark)
    if kind in GA_OPEN:
        stroke(lf,[(a,hem(fig,kind,a)-.062) for a in range(-76,77,4)],hi,.011)
    # Closed shell has a low, separate armored jaw and dark visor aperture.
    eye=fig.face['eye_f']
    if kind==GA_CLOSED:
        def visor_y(a):
            aa=abs(wrap180(a))
            return eye+.044-.020*smoothstep(0.,44.,aa)+.028*smoothstep(44.,78.,aa)
        def visor(a,y): return min((78.-abs(wrap180(a)))/90.,.072-abs(f(y)-visor_y(a)))
        pt.flat(region(visor),dark)
        pt.flat(region(lambda a,y:min((69.-abs(wrap180(a)))/90.,.032-abs(f(y)-visor_y(a)+.002*smoothstep(40.,78.,abs(wrap180(a)))))), '#e8ac47')
        stroke(lf,[(a,visor_y(a)-.009-.004*smoothstep(46.,72.,abs(a))) for a in range(-67,68,3)],'#fff0b3',.017)
        for sign in (-1.,1.):
            a0=sign*57.
            panel(a0,28.,eye+.105,.91,shade(color,.30))
            # Angled cheek plates and a beveled lower jaw, rather than a
            # single cylindrical mask with a slot cut across it.
            panel(a0,19.,eye+.15,.84,light(color,.16))
            stroke(lf,[(sign*34.,eye+.12),(sign*48.,.76),(sign*73.,.89)],steel,.020)
            stroke(lf,[(sign*39.,eye+.14),(sign*51.,.75)],dark,.020)
        panel(0.,25.,.74,1.02,dark)
        panel(0.,18.,.79,.97,steel)
        panel(0.,11.,.77,.99,shade(color,.18))
        for y in (.82,.87,.92):
            stroke(lf,[(-13.,y),(13.,y)],dark,.016)
        stroke(lf,[(-18.,.78),(-8.,.86),(0.,.95),(8.,.86),(18.,.78)],steel,.017)
        # Rear seam and latch.
        panel(180.,26.,.63,.90,dark)
        stroke(lf,[(a,.72) for a in range(160,201,5)],steel,.018)
    else:
        # The clear shield follows a face-fitting surface; it is a separate
        # tinted material drawn over the visible face, not a flat screen decal.
        glass=fig.head.shell(.8*fig.k)
        if kind!='authority_patrol_helmet':
            top=eye-.105; bottom=eye+(.11 if kind=='authority_ops_helmet' else .065)
            def vm(a,y):
                return min((81.-abs(wrap180(a)))/90.,f(y)-top,bottom-f(y)-.03*smoothstep(45.,81.,abs(wrap180(a))))
            polys=region(vm,glass)
            pt.flat(polys,'#e7ac4a' if kind=='authority_ops_helmet' else '#a9c2cf',opacity=.42 if kind=='authority_ops_helmet' else .26)
            for yy in (top+.004,bottom-.012):
                stroke(glass,[(a,yy-.025*smoothstep(45.,81.,abs(a))) for a in range(-78,79,4)],hi if kind=='authority_ops_helmet' else steel,.018)
        # Chin straps run from the temple hardware around the jaw.
        for sign in (-1.,1.):
            path=[(sign*a,fig.fy(y)) for a,y in ((86,.64),(72,.76),(48,.93),(20,.99),(0,1.0))]
            for run in surface_line(ctx,fig.head,path,out=.32*fig.k,thresh=.10):
                pt.line(run,dark,.039*hh,fixed=True)
                pt.line(run,steel,.012*hh,fixed=True)
    # Side housings are attached to the helmet, with recessed ring contacts.
    module=lf.shell(.7*fig.k,cap_top=False)
    for a in (-99.,99.):
        for w,h,tint in ((20.,.158,dark),(17.,.137,steel),(14.,.111,shade(color,.28)),(10.,.077,gold),(6.6,.050,dark)):
            _surface_disc(ctx,pt,module,a,.50,w,h,tint)
        _surface_disc(ctx,pt,module,a,.50,3.5,.029,hi if kind=='authority_ops_helmet' else steel)
        if kind=='authority_ops_helmet' and ctx.view.facing(a)>.12:
            # The aerial is attached to the top of the ear housing. A
            # short angled base intersects the housing in all five views.
            a1=math.copysign(111.,a)
            x,y,z=module.point(a1,fig.fy(.47),.015*hh)
            u,v,w=lf.point(a1,fig.fy(.24),.01*hh)
            tip=(u,v-.12*hh,w-.035*hh)
            line=[ctx.p((x,y,z)),ctx.p((u,v,w)),ctx.p(tip)]
            pt.line(line,dark,.068*hh,fixed=True)
            pt.line(line,steel,.027*hh,fixed=True)
    # Ring seal on the front, divided by a gate threshold bar.
    badge_y=.15 if kind in GA_OPEN else eye-.20
    if ctx.view.facing(0)>.16:
        _surface_disc(ctx,pt,lf,0.,badge_y,15.,.057,gold)
        _surface_disc(ctx,pt,lf,0.,badge_y,10.,.035,shade(color,.3))
        stroke(lf,[(0.,badge_y-.068),(0.,badge_y+.068)],hi,.015)
