"""Optional three-piece lounge suit on the same fitted shells as CharGen.

A separate waistcoat follows the shirt and remains behind the jacket. Its
V opening and necktie live on the underlying surface, not in screen space.
The jacket uses the ordinary shared notched lapel and sleeve construction.
"""
import math

from .drawkit import Part, surface_polyline, visible
from .garment import fitted_top
from .geometry import loft_region, wrap180, smoothstep
from .svgout import FINE, INK, light, shade
from .wear import _buttons, opening_edge


def jacket_opening(fig, shell):
    """V at the chest, closed button stance at the waist, slight hem release.

    Insets are still physical distances on the jacket surface.
    """
    if fig.spec.outfit.suit_style == "open_collar":
        return opening_edge(fig, shell, 38., 24.)
    if fig.spec.outfit.suit_style == "period":
        return opening_edge(fig, shell, 32., 22.)
    def width_scale(y):
        close = smoothstep(fig.y_chest+.09*fig.T, fig.y_belt, y)
        release = smoothstep(fig.y_belt+.04*fig.T, fig.y_crotch, y)
        return 1.-.96*close+.17*release
    return opening_edge(fig, shell, 21., 33., width_scale=width_scale)


def inner_parts(ctx, feature, outer, *, cravat=False):
    fig, o = ctx.fig, ctx.fig.spec.outfit
    T, k = fig.T, fig.k
    period = not cravat and o.suit_style == "period"
    open_collar = not cravat and o.suit_style == "open_collar"
    shirt = fitted_top(ctx)[1]
    # Half the ordinary outer shell's clearance; no extra skeleton or
    # jacket-sized underlayer. The material has its own V neckline.
    vest = shirt.shell(.23*k)
    col = o.trim_color or shade(o.outer_color, .12)
    top = fig.y_nb+.035*T
    point = (fig.y_nb+.13*T if cravat else
             fig.y_chest+(-.065 if open_collar else .025 if period else .13)*T)
    hem = min(fig.y_crotch-.035*T, fig.y_belt+.085*T)
    def neck_y(a):
        return top+(point-top)*max(0.,1.-abs(wrap180(a))/38.)
    def waistcoat(a,y):
        aa = abs(wrap180(a))
        # Only the front is exposed; side/back remain under the jacket.
        return min(y-neck_y(a),hem-y,(74.-aa)*.20)
    p = ctx.new()
    p.region(loft_region(ctx.view,vest,top,hem,waistcoat,step=.20*k),col,outline=FINE*.74)
    p.flat(loft_region(ctx.view,vest,top,hem,lambda a,y:min(waistcoat(a,y),(-a-6.)*.20),step=.22*k),shade(col,.12))
    if not cravat and o.waistcoat_motif == "celestial":
        celestial_motif(ctx,p,vest,waistcoat,point,hem)
    else:
        _buttons(ctx,p,vest,[0.],point+.07*T,hem-.045*T,3,shade(col,.29))
    if period:
        # Sewn to the curved waistcoat surface, not the screen or jacket.
        chain=[(-23.+46.*i/24.,fig.y_belt-.08*T+.055*T*4*(i/24.)*(1.-i/24.))
               for i in range(25)]
        surface_polyline(ctx,p,vest,chain,'#a76d36',FINE*1.08)
        surface_polyline(ctx,p,vest,chain,'#f4ce68',FINE*.63)
        for a,y in (chain[0],chain[-1]):
            if visible(ctx,a,.12):
                p.dot(ctx.p(vest.point(a,y,.24*k)),.40*k,'#eac26c')
    # A conventional dark tie with a small knot. The blade ends underneath
    # the waistcoat's V; the shirt remains visible to either side.
    tie=ctx.new(); y0=fig.y_nb+.038*T; knot_bottom=y0+(.035 if cravat else .055)*T
    tie_end=point+.015*T
    def knot(a,y):
        u=max(0.,min(1.,(y-y0)/(knot_bottom-y0)))
        return min(((13. if cravat else 6.5)-3.*u-abs(wrap180(a)))*.20,y-y0,knot_bottom-y)
    def blade(a,y):
        u=max(0.,min(1.,(y-knot_bottom)/(tie_end-knot_bottom)))
        return min(((9. if cravat else 3.)+2.7*u-abs(wrap180(a)))*.20,y-knot_bottom,tie_end-y,
                   neck_y(a)-y)
    tie_shell=shirt.shell(.12*k)
    if period:
        mid=y0+.030*T
        def bow(a,y):
            aa=abs(wrap180(a))
            return min((22.-aa)*.20,(aa-3.)*.20,
                       .014*T+.025*T*aa/22.-abs(y-mid))
        def centre(a,y):
            return min((5.5-abs(wrap180(a)))*.20,.020*T-abs(y-mid))
        for mask in (bow,centre):
            tie.region(loft_region(ctx.view,tie_shell,mid-.045*T,mid+.045*T,mask,step=.10*k),
                       o.accent_color,outline=FINE*.7)
    elif not open_collar:
        for start,end,mask in ((y0,knot_bottom,knot),(knot_bottom,tie_end,blade)):
            tie.region(loft_region(ctx.view,tie_shell,start,end,mask,step=.12*k),o.accent_color,outline=FINE*.7)
    out=[]
    # Above tucked pelvis but below the enclosing jacket. Both pieces share
    # the jacket's feature, so hiding it cannot leave a phantom waistcoat.
    if tie.els:
        out.append(Part('torso__suit_tie','torso',31.91,tie.els,'Cravat' if cravat else 'Bow tie' if period else 'Necktie',feature=feature))
    if p.els:
        out.append(Part('torso__suit_waistcoat','torso',32.,p.els,'Waistcoat',feature=feature))
    return out



def celestial_motif(ctx, p, shell, coverage, top, hem):
    """Small sewn celestial emblems, in the waistcoat's own surface coordinates.

    Project the perimeter rather than a screen-space circle. The moon is on
    the wearer's right, including in a mirrored facing. Clip at the visible
    arc and neckline by retaining only motifs completely within that arc;
    the overlying jacket occludes any remaining covered portions.
    """
    span = hem - top
    if span <= 0.:
        return
    sign = ctx.view.lateral
    def paint(a, v, radius, colour, points):
        y = top+v*span
        r = radius*span
        da = math.degrees(r/max(shell.section(y).rx, .1))
        coords = [(sign*(a+da*u),y+r*w) for u,w in points]
        if not all(coverage(b,z)>=0. and visible(ctx,b,.025) for b,z in coords):
            return
        p.flat([[ctx.view.project(shell.point(b,z,.04*ctx.fig.k)) for b,z in coords]],colour)
    circle = [(math.cos(i*math.tau/32),math.sin(i*math.tau/32)) for i in range(32)]
    # A real crescent perimeter: outer and inner arcs meet at two cusps.
    offset = .58
    inner = .90
    x = (1.+offset**2-inner**2)/(2.*offset)
    a = math.acos(x)
    b = math.atan2(math.sin(a),x-offset)
    moon = [(math.cos(a+(math.tau-2*a)*i/24), math.sin(a+(math.tau-2*a)*i/24))
            for i in range(25)]
    moon += [(offset+inner*math.cos(-b-(math.tau-2*b)*i/24),
              inner*math.sin(-b-(math.tau-2*b)*i/24)) for i in range(1,24)]
    paint(0.,.26,.086,'#fcd66e',circle)
    paint(-13.,.57,.082,'#ecf0fa',moon)
    star = [(math.sin(i*math.pi/5)*(1. if i%2==0 else .42),
             -math.cos(i*math.pi/5)*(1. if i%2==0 else .42)) for i in range(10)]
    for a,v in ((-19.,.17),(17.,.40),(-23.,.39),(15.,.70),(-15.,.83),(20.,.90),(3.,.08)):
        paint(a,v,.034,'#fcd66e',star)

def jacket_details(ctx, p, shell, edge, hem):
    """Quiet welt pockets and edge stitching on the outer jacket surface."""
    fig, o = ctx.fig, ctx.fig.spec.outfit
    T, k = fig.T, fig.k
    y=fig.y_belt+.045*T
    if y >= hem-.04*T:
        return
    for sign in (-1.,1.):
        start=edge(y,2.2*k); end=min(70.,edge(y,6.6*k))
        if end>start+2.:
            points=[(sign*(start+(end-start)*i/12),y-.018*T*i/12) for i in range(13)]
            surface_polyline(ctx,p,shell,points,shade(o.outer_color,.36),FINE*.74)
            surface_polyline(ctx,p,shell,[(a,yy+.45*k) for a,yy in points],light(o.outer_color,.18),FINE*.62)
    for y in (fig.y_belt-.015*T, fig.y_belt+.065*T):
        if y < hem-.03*T:
            a=edge(y,.45*k)
            if visible(ctx,a,.18):
                p.dot(ctx.p(shell.point(a,y,.24*k)),.43*k,shade(o.outer_color,.44))
                p.dot(ctx.p(shell.point(a,y,.30*k)),.26*k,shade(o.outer_color,.22))
    y=fig.y_chest-.03*T
    a0=edge(y,3.6*k); a1=min(68.,edge(y,6.7*k))
    if a1>a0+2.:
        surface_polyline(ctx,p,shell,[(a0+(a1-a0)*i/12,y-.009*T*i/12) for i in range(13)],shade(o.outer_color,.40),FINE*.72)


def frock_opening(fig, shell, *, sweep=0.):
    """High collar, close chest and a released waist on a period coat."""
    def width_scale(y):
        # Open the throat and chest enough for the folded shirt points
        # and lapels. Keep the belt and hanging-panel cut unchanged.
        return .64+.34*(1.-smoothstep(fig.y_sh,fig.y_under,y))+.48*smoothstep(fig.y_under, fig.y_belt, y)
    edge = opening_edge(fig, shell, 25., 17., width_scale=width_scale)
    if not sweep:
        return edge
    def swept(y, inset=0.):
        # A swung-open placket rotates away from the waist. Keep the collar
        # and chest attached, and use the same cut on the sewn lower panels.
        w = sweep*smoothstep(fig.y_chest+.015*fig.T, fig.y_belt-.09*fig.T, y)
        a = edge(y, inset)
        return a + w*max(0., 76.-edge(y))
    return swept


def frock_details(ctx, pt, shell, edge, bottom):
    """Two rows of brass buttons and a seam along the fitted opening."""
    fig = ctx.fig
    T, k = fig.T, fig.k
    for sign in (-1., 1.):
        for i in range(3):
            y=fig.y_chest+.01*T+i*.095*T
            if y >= bottom-.025*T:
                continue
            a=sign*edge(y,1.75*k)
            if visible(ctx,a,.18):
                pt.dot(ctx.p(shell.point(a,y,.22*k)),.91*k,'#61462e')
                pt.dot(ctx.p(shell.point(a,y,.30*k)),.72*k,'#e9ad43')
                x,z=ctx.p(shell.point(a,y,.34*k))
                pt.dot((x-.18*k,z-.20*k),.25*k,'#ffe3a1')
        ys=[fig.y_nb+.04*T+(bottom-fig.y_nb-.06*T)*i/24 for i in range(25)]
        surface_polyline(ctx,pt,shell,[(sign*edge(y,.5*k),y) for y in ys],
                         shade(fig.spec.outfit.outer_color,.34),FINE*.65)


def frock_back_tab(ctx, pt, shell):
    """Buttoned waist tab follows the rear of the coat, not the trousers."""
    fig=ctx.fig; k=fig.k; y=fig.y_belt-.065*fig.T
    def margin(a,h):
        return min((abs(wrap180(a))-147.)*.20, 1.25*k-abs(h-y))
    tab=shell.shell(.27*k)
    pt.region(loft_region(ctx.view,tab,y-1.25*k,y+1.25*k,margin,step=.16*k),
              shade(fig.spec.outfit.outer_color,.14),outline=FINE*.85)
    for a in (-159.,159.):
        if visible(ctx,a,.15):
            pt.dot(ctx.p(tab.point(a,y,.12*k)),.83*k,'#61462e')
            pt.dot(ctx.p(tab.point(a,y,.19*k)),.65*k,'#e9ad43')
