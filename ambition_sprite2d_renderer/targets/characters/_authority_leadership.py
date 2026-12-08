"""Civilian Gate Authority dress, independent of the military rank system."""
from __future__ import annotations

from ...chargen.drawkit import Part, SIDES, shaded_region, surface_polyline, tube3
from ...chargen.garment import outer_shell
from ...chargen.geometry import Loft, RingKey, wrap180
from ...chargen.headdraw import _smooth_human_ear
from ...chargen.svgout import FINE, shade, light
from ...chargen.wear import outer_sleeve_profile
from .._authority_insignia import polygons
from . import _gatewright_gear, _authority_state_gear


def commissioner_mantle(ctx, zmap):
    """Tailored shoulder yoke, angular gold piping and a single office seal.

    The yoke is fitted to the coat shell. Its short sleeve continuations
    follow the actual arm bones rather than bridging moving joints.
    """
    fig = ctx.fig
    o = fig.spec.outfit
    T, k = fig.T, fig.k
    gold = o.accent_color
    cloth = light(o.outer_color, .105)
    shell = outer_shell(ctx).shell(.32*k)
    top = fig.torso.top
    def hem(a):
        # A pointed, shallow ceremonial mantle over the upper coat.
        aa = abs(wrap180(a))
        return fig.y_sh + T*(.17 + .13*abs(aa-90.)/90.)
    bottom = fig.y_sh + .31*T
    def margin(a,y):
        return min(y-top, hem(a)-y)
    pt = ctx.new()
    shaded_region(ctx,pt,shell,top,bottom,cloth,margin,lit=True)
    angles = list(range(-180,181,4))
    surface_polyline(ctx,pt,shell,[(a,hem(a)-.024*T) for a in angles],gold,FINE*2.3)
    surface_polyline(ctx,pt,shell,[(a,hem(a)-.050*T) for a in angles],shade(gold,.17),FINE*.70)
    # One clasp, not a military ribbon rack. Centered for symmetry and
    # independently readable from the front and both oblique views.
    cy = fig.y_sh + .128*T
    if ctx.view.facing(0.) > .35:
        def project(x,y):
            return ctx.p(shell.point(21.*x,cy+.070*T*y,.32*k))
        pt.flat(polygons(project),gold)
    # A second seal on the back of the yoke identifies the institution.
    if ctx.view.facing(180.) > .35:
        def project_back(x,y):
            return ctx.p(shell.point(180.+21.*x,cy+.070*T*y,.32*k))
        pt.flat(polygons(project_back),gold)
    parts=[Part('commissioner_mantle','torso',33.45,pt.els,'Civilian dress mantle')]
    # A stand collar, fitted to the neck instead of painted over the head.
    # Keep the front just below the chin, and the rear a little higher.
    neck=fig.neck.shell(.64*k)
    collar_top=max(neck.top,fig.chin+.07*fig.hh)
    collar_bottom=min(neck.bottom,fig.y_nb+.7*k)
    if collar_bottom>collar_top:
        pt=ctx.new()
        shaded_region(ctx,pt,neck,collar_top,collar_bottom,o.outer_color,lit=True)
        surface_polyline(ctx,pt,neck,[(a,collar_top+.025*fig.hh) for a in angles],gold,FINE*2.0)
        # Narrow ivory facing; visual distinction from the uniformed officer.
        for sign in (-1.,1.):
            surface_polyline(ctx,pt,neck,[(sign*14.,collar_top+.035*fig.hh),(sign*9.,collar_bottom-.025*fig.hh)],o.top_color,FINE*2.3)
        parts.append(Part('commissioner_stand_collar','torso',33.55,pt.els,'Stand collar'))
    for depth,side,_ in SIDES:
        for upper,spans in ((True,((.015,.20),)),(False,((.78,.82),(.87,.91)))):
            arm=outer_sleeve_profile(ctx,side,upper)
            if arm is None: continue
            sleeve=arm.shell(.18*k,.18*k)
            pt=ctx.new()
            if upper:
                tube3(ctx,pt,sleeve.a,sleeve.b,sleeve.r0,sleeve.r1,cloth,
                      profile=sleeve,span=spans[0],round_a=True,round_b=False)
                cap=sleeve.outline(ctx.view,*spans[0],round_a=True,round_b=False)
                pt.line(cap.end_cap,gold,FINE*2.0,smooth=False)
            else:
                for span in spans:
                    edge=sleeve.outline(ctx.view,*span,round_a=False,round_b=False)
                    pt.flat([edge.polygon],gold)
            bone=f'{depth}_arm_{"u" if upper else "l"}'
            parts.append(Part(f'{bone}_civilian_dress_trim',bone,zmap[bone]+.74,pt.els,'Civilian sleeve trim'))
    return parts


def delta_earrings(ctx,zmap):
    """Small bilateral gold pendants fitted to the lower pinna.

    The projected triangle follows the ear plane and the head track.
    """
    if ctx.fig.species != 'human': return []
    fig=ctx.fig
    parts=[]
    gold=fig.spec.outfit.accent_color
    hh=fig.hh
    for sign in (-1.,1.):
        # Outer ear angles near +/-96 degrees; only its near face is exposed.
        if max(ctx.view.facing(sign*70.),ctx.view.facing(sign*110.)) < .30: continue
        ear=_smooth_human_ear(fig,sign)['outer']
        x,y,z=max(ear,key=lambda q:q[1])
        # The bail is attached to the lobe, not to an approximate screen point.
        center=(x+sign*.014*hh,y,z)
        pts=[ctx.p((center[0]+sign*.65*u*hh,center[1]+v*hh,center[2]-.76*u*hh))
             for u,v in ((0.,.02),(-.063,.15),(.063,.15),(0.,.02))]
        pt=ctx.new()
        pt.line(pts,gold,FINE*1.9,smooth=False)
        parts.append(Part('delta_earring_right' if sign<0 else 'delta_earring_left',
                          'head',51.8,pt.els,'Gold delta pendant'))
    return parts


def inspector_dress(ctx, zmap):
    """Raised-collar security greatcoat, with a fitted angular shoulder yoke.

    Cloth and insignia are projected on the coat/neck shells, not drawn at
    screen offsets. The upper sleeve continuations follow their arm bones.
    The ordinary coat's articulated lower panels and gloves remain in use.
    """
    fig, o = ctx.fig, ctx.fig.spec.outfit
    if o.outer != 'coat':
        return []
    T, k, hh = fig.T, fig.k, fig.hh
    cloth = o.outer_color
    trim = o.trim_color or light(cloth,.24)
    brass = o.accent_color
    shell = outer_shell(ctx).shell(.42*k)
    angles = list(range(-180,181,4))
    top = shell.top
    def edge(a):
        aa = abs(wrap180(a))
        # A broad, shallow back yoke; a point where each front facing ends.
        return fig.y_sh + T*(.135 + .095*max(0.,1.-abs(aa-22.)/44.) + .035*max(0.,(aa-105.)/75.))
    pt = ctx.new()
    shaded_region(ctx,pt,shell,top,fig.y_sh+.25*T,light(cloth,.095),
                  lambda a,y:min(y-top,edge(a)-y),lit=True)
    surface_polyline(ctx,pt,shell,[(a,edge(a)-.017*T) for a in angles],trim,FINE*1.35)
    # Two angular facings lead into the closed front. No bright medal rack.
    for sign in (-1.,1.):
        surface_polyline(ctx,pt,shell,[(sign*14.,fig.y_sh+.04*T),
                            (sign*31.,fig.y_sh+.10*T),(sign*16.,fig.y_sh+.18*T)],
                         shade(trim,.1),FINE*1.7)
    # A single small badge on the chest; the mirrored view keeps the seal
    # on the same anatomical side, not whichever side faces the observer.
    a=-22.*ctx.view.lateral
    cy=fig.y_sh+.29*T
    if ctx.view.facing(a)>.35:
        badge_shell=shell.shell(.16*k)
        def plaque(x,y): return ctx.p(badge_shell.point(a+13.*x,cy+.047*T*y,.10*k))
        pt.region([[plaque(-1.,-.95),plaque(1.,-.95),plaque(1.,.47),
                    plaque(0.,1.05),plaque(-1.,.47)]],shade(cloth,.31),outline=FINE*.85)
        pt.flat(polygons(lambda x,y:plaque(.69*x,.70*y)),brass)
    # A closed placket and two welt pockets distinguish a tailored coat
    # from body armour. All are painted on the fitted torso surface.
    low=fig.y_belt-.075*T
    for sign in (-1.,1.):
        surface_polyline(ctx,pt,shell,[(sign*9.,fig.y_sh+.25*T),
                     (sign*7.,fig.y_sh+.43*T),(sign*7.,low)],shade(cloth,.36),FINE*1.15)
        surface_polyline(ctx,pt,shell,[(sign*36.,fig.y_sh+.49*T),
                     (sign*58.,fig.y_sh+.52*T)],shade(cloth,.48),FINE*2.0)
        surface_polyline(ctx,pt,shell,[(sign*36.,fig.y_sh+.475*T),
                     (sign*58.,fig.y_sh+.505*T)],trim,FINE*.72)
    for y in (fig.y_sh+.37*T,fig.y_sh+.47*T,fig.y_sh+.57*T):
        if y<low and ctx.view.facing(0.)>.30:
            pt.dot(ctx.p(shell.point(0.,y,.20*k)),.34*k,shade(trim,.27))
    # A muted back seam, echoing the triangular gateway without a large logo.
    for sign in (-1.,1.):
        surface_polyline(ctx,pt,shell,[(180.+sign*49.,fig.y_sh+.07*T),
                                     (180.,fig.y_sh+.15*T)],trim,FINE*1.15)
    parts=[Part('inspector_yoke','torso',33.46,pt.els,'Security coat shoulder yoke')]

    # The tall collar is an open curved shell with the rear edge higher
    # than the front. Its visible surface goes below the head in front
    # views and over the lower nape in rear views.
    y0=fig.chin-.27*hh
    y1=fig.y_nb+.18*(fig.y_sh-fig.y_nb)
    n=fig.neck.section(fig.chin+.08*hh)
    j=fig.skull.section(fig.chin-.17*hh)
    collar=Loft([
        RingKey(y0,max(n.rx+2.0*k,j.rx+2.25*k),max(n.rzf+1.6*k,j.rzf+1.5*k),
                max(n.rzb+2.1*k,j.rzb+1.6*k),j.cl,j.cz,2.5),
        RingKey(fig.chin+.13*hh,n.rx+1.75*k,n.rzf+1.7*k,n.rzb+1.8*k,n.cl,n.cz,2.4),
        RingKey(y1,shell.section(y1).rx*.83,shell.section(y1).rzf*.86,
                shell.section(y1).rzb*.87,n.cl,n.cz,2.3),
    ],shape_preserving=True)
    def rim(a):
        aa=abs(wrap180(a))
        return y0 + .31*hh*max(0.,1.-aa/100.) - .022*hh*max(0.,1.-abs(aa-66.)/28.)
    def coverage(a,y):
        return min(y-rim(a),y1-y,(abs(wrap180(a))-29.)*.12)
    pt=ctx.new()
    shaded_region(ctx,pt,collar,y0,y1,shade(cloth,.20),coverage,lit=True)
    for sign in (-1.,1.):
        surface_polyline(ctx,pt,collar,[(sign*a,rim(sign*a)+.045*hh) for a in range(32,181,4)],trim,FINE*1.65)
        surface_polyline(ctx,pt,collar,[(sign*31.,rim(sign*31.)+.045*hh),(sign*31.,y1-.045*hh)],trim,FINE*1.35)
    # The collar belongs to the torso; the rear observer sees it over the
    # bottom of the head. In front/side views keep it behind the beard/face.
    parts.append(Part('inspector_raised_collar','torso',55.2 if ctx.view.c<-.45 else 34.1,
                      pt.els,'Raised security collar'))

    # Discrete cloth belt and dark square clasp (not a ceremonial sash).
    pt=ctx.new()
    b=fig.y_belt+.01*T
    shaded_region(ctx,pt,shell.shell(.20*k),b-.035*T,b+.035*T,shade(cloth,.38),lit=True)
    if ctx.view.facing(0.)>.30:
        def q(a,y):return ctx.p(shell.point(a,y,.65*k))
        pt.region([[q(-12,b-.035*T),q(12,b-.035*T),q(12,b+.035*T),q(-12,b+.035*T)]],trim,outline=FINE*.7)
        pt.flat([[q(-7,b-.020*T),q(7,b-.020*T),q(7,b+.020*T),q(-7,b+.020*T)]],shade(cloth,.45))
        pt.line([q(0,b-.022*T),q(0,b+.022*T)],brass,FINE*1.4,smooth=False)
    parts.append(Part('inspector_belt','torso',33.6,pt.els,'Greatcoat belt'))
    for depth,side,_ in SIDES:
        for upper in (True,False):
            arm=outer_sleeve_profile(ctx,side,upper)
            if arm is None: continue
            sleeve=arm.shell(.13*k,.13*k)
            pt=ctx.new()
            if upper:
                tube3(ctx,pt,sleeve.a,sleeve.b,sleeve.r0,sleeve.r1,light(cloth,.095),
                      profile=sleeve,span=(.01,.19),round_a=True,round_b=False)
                pt.line(sleeve.outline(ctx.view,.01,.19,round_a=True,round_b=False).end_cap,
                        trim,FINE*1.7,smooth=False)
            else:
                pt.flat([sleeve.outline(ctx.view,.76,.89,round_a=False,round_b=False).polygon],shade(cloth,.23))
                for lo,hi in ((.76,.785),(.865,.89)):
                    pt.flat([sleeve.outline(ctx.view,lo,hi,round_a=False,round_b=False).polygon],trim)
            bone=f'{depth}_arm_{"u" if upper else "l"}'
            parts.append(Part(f'{bone}_inspector_trim',bone,zmap[bone]+.74,pt.els,'Security sleeve facing'))
    return parts


def diplomatic_stole(ctx, zmap):
    """Woven formal stole: a shoulder wrap and paired hanging panels.

    Trim and motifs are projected on the cloth. Symmetry preserves the
    costume in mirrored rows; sleeve facings follow the shared arm rig.
    """
    fig, o = ctx.fig, ctx.fig.spec.outfit
    if o.outer != 'coat':
        return []
    T, k = fig.T, fig.k
    fabric = o.trim_color or '#65415f'
    gold, lining = o.accent_color, o.top_color
    shell = outer_shell(ctx).shell(.48*k)
    top, low = shell.top, fig.y_belt-.035*T
    def hem(a):
        aa = abs(wrap180(a))
        return fig.y_sh+T*(.13+.08*max(0.,1.-abs(aa-90.)/90.))
    def center(y):
        return 35.-12.*max(0.,min(1.,(y-fig.y_sh)/(.50*T)))
    def width(y):
        return 16.+3.*max(0.,min(1.,(y-fig.y_sh)/(.50*T)))
    def covered(a,y):
        u=abs(wrap180(a))
        tail=min(low-y-.06*T*abs(u-center(y))/width(y),y-fig.y_sh,
                 (width(y)-abs(u-center(y)))*.25)
        return max(min(y-top,hem(a)-y),tail)
    pt=ctx.new()
    shaded_region(ctx,pt,shell,top,low,fabric,covered,lit=True)
    def border(a,y):
        return min(covered(a,y),.027*T-abs(y-(hem(a)-.046*T)))
    shaded_region(ctx,pt,shell,top,low,lining,border,ink=False,shade_frac=0.)
    angles=list(range(-180,181,3))
    for offset, thick in ((.018,1.35),(.071,.95)):
        surface_polyline(ctx,pt,shell,[(a,hem(a)-offset*T) for a in angles],gold,FINE*thick)
    start,end=fig.y_sh+.205*T,low-.038*T
    if end>start:
        for sign in (-1.,1.):
            for edge in (-1.,1.):
                points=[(sign*(center(y)+edge*(width(y)-3.)),y)
                        for y in (start,start+.10*T,start+.20*T,end-.035*T)]
                points=sorted(((a,y) for a,y in points if covered(a,y)>0),key=lambda p:p[1])
                if len(points)>1:
                    surface_polyline(ctx,pt,shell,points,gold,FINE*1.25)
            for y in (start+.018*T,start+.115*T,start+.212*T):
                if y+.066*T>=end:continue
                pts=[(sign*(center(y)-10.),y+.06*T),(sign*center(y+.03*T),y),
                     (sign*(center(y)+10.),y+.06*T)]
                if all(covered(a,z)>0 for a,z in pts):
                    surface_polyline(ctx,pt,shell,pts,gold,FINE*1.45)
    for a in (0.,180.):
        if ctx.view.facing(a)<.46:continue
        cy=fig.y_sh+.070*T
        def q(x,y):return ctx.p(shell.point(a+16.*x,cy+.046*T*y,.22*k))
        pt.region([[q(-1.,0.),q(0.,-1.),q(1.,0.),q(0.,1.)]],lining,outline=FINE)
        pt.flat(polygons(lambda x,y:q(.65*x,.68*y)),gold)
    parts=[Part('diplomatic_stole','torso',33.43,pt.els,'Patterned diplomatic stole')]
    # A narrow cloth girdle closes the coat at the waist. This anchors the
    # lower panels visually, while preserving the actual coat openings.
    pt=ctx.new()
    y=fig.y_belt-.008*T
    belt=shell.shell(.23*k)
    shaded_region(ctx,pt,belt,y-.041*T,y+.041*T,lining,lit=True)
    for offset in (-.028,.028):
        surface_polyline(ctx,pt,belt,[(a,y+offset*T) for a in angles],gold,FINE*.95)
    if ctx.view.facing(0.)>.33:
        def q(x,dy):return ctx.p(belt.point(14.*x,y+.037*T*dy,.28*k))
        pt.region([[q(-1,-.90),q(1,-.90),q(1,.90),q(-1,.90)]],gold,outline=FINE*.85)
        pt.flat([[q(-.72,-.66),q(.72,-.66),q(.72,.66),q(-.72,.66)]],lining)
        pt.flat(polygons(lambda x,dy:q(.54*x,.59*dy)),gold)
    parts.append(Part('diplomatic_girdle','torso',33.55,pt.els,'Woven dress girdle'))
    for depth,side,_ in SIDES:
        for upper in (True,False):
            profile=outer_sleeve_profile(ctx,side,upper)
            if profile is None:continue
            sleeve=profile.shell(.16*k,.16*k)
            pt=ctx.new()
            if upper:
                tube3(ctx,pt,sleeve.a,sleeve.b,sleeve.r0,sleeve.r1,fabric,
                      profile=sleeve,span=(.015,.22),round_a=True,round_b=False)
                pt.line(sleeve.outline(ctx.view,.015,.22,round_a=True,round_b=False).end_cap,
                        gold,FINE*1.65,smooth=False)
            else:
                pt.flat([sleeve.outline(ctx.view,.76,.93,round_a=False,round_b=False).polygon],lining)
                for lo,hi in ((.76,.79),(.89,.93)):
                    pt.flat([sleeve.outline(ctx.view,lo,hi,round_a=False,round_b=False).polygon],gold)
            bone=f'{depth}_arm_{"u" if upper else "l"}'
            parts.append(Part(f'{bone}_diplomatic_trim',bone,zmap[bone]+.74,pt.els,'Woven shoulder and cuff facings'))
    return parts


def woven_headband(ctx,zmap):
    """Gold-edged cloth fitted to the volumetric human haircut."""
    from ...chargen import hairdesign
    from ...chargen.headdraw import hair_thickness
    fig,o=ctx.fig,ctx.fig.spec.outfit
    cut=fig.spec.hair.style
    if not hairdesign.supported(fig,cut):return []
    hh=fig.hh
    shell=hairdesign.surface(fig,cut,hair_thickness(fig,cut),ctx.view.lateral).shell(.035*hh)
    fabric=o.trim_color or '#65415f'
    gold=o.accent_color
    def mid(a):return fig.fy(.13+.21*abs(wrap180(a))/180.)
    def margin(a,y):return .076*hh-abs(y-mid(a))
    pt=ctx.new()
    shaded_region(ctx,pt,shell,fig.fy(.04),fig.fy(.43),gold,margin,lit=True)
    shaded_region(ctx,pt,shell,fig.fy(.04),fig.fy(.43),fabric,
                  lambda a,y:.046*hh-abs(y-mid(a)),ink=False,shade_frac=0.)
    angles=list(range(-180,181,4))
    for offset in (-.055,.055):
        surface_polyline(ctx,pt,shell,[(a,mid(a)+offset*hh) for a in angles],shade(gold,.17),FINE*.72)
    for a in range(-165,180,30):
        points=[(a-8,mid(a-8)+.025*hh),(a,mid(a)-.025*hh),(a+8,mid(a+8)+.025*hh)]
        surface_polyline(ctx,pt,shell,points,gold,FINE*.95)
    return [Part('woven_headband','head',52.6,pt.els,'Gold-edged woven headband')]


def registrar_dress(ctx, zmap):
    """Civil-service coat facings, high collar and restrained office insignia.

    Surface decorations follow the shell; short cuff and shoulder facings
    follow the arm segments, including the animated depth groups.
    """
    fig, o = ctx.fig, ctx.fig.spec.outfit
    if o.outer != 'coat':
        return []
    T, k, hh = fig.T, fig.k, fig.hh
    gold = o.accent_color
    facing = o.trim_color or light(o.outer_color, .22)
    shell = outer_shell(ctx).shell(.30*k)
    pt = ctx.new()
    top = fig.torso.top
    bottom = fig.y_belt-.035*T
    # Long angular facings and narrow inset gold edges. Unlike the First
    # Commissioner's cape-like yoke these taper in towards the waist.
    def center(y):
        u = max(0., min(1., (y-fig.y_sh)/(bottom-fig.y_sh)))
        return 40.-21.*u
    def width(y):
        u = max(0., min(1., (y-fig.y_sh)/(bottom-fig.y_sh)))
        return 12.-6.*u
    for sign in (-1., 1.):
        def margin(a,y):
            return min((width(y)-abs(wrap180(a-sign*center(y))))*.25, y-top, bottom-y)
        shaded_region(ctx,pt,shell,top,bottom,facing,margin,lit=True)
        for off in (-1.,1.):
            points=[(sign*(center(y)+off*(width(y)-1.7)),y) for y in
                    [top+(bottom-top)*i/28 for i in range(1,28)]]
            surface_polyline(ctx,pt,shell,points,gold,FINE*1.25)
    # One seal on the sternum, separate from the facings. A dark lozenge
    # supports the small mark so it is legible against the navy coat.
    cy=fig.y_sh+.20*T
    if ctx.view.facing(0.)>.22:
        def q(x,y):return ctx.p(shell.point(12.*x,cy+.058*T*y,.28*k))
        pt.region([[q(0,-1.32),q(1.12,0),q(0,1.32),q(-1.12,0)]],shade(o.outer_color,.28),outline=FINE*.8)
        pt.flat(polygons(lambda x,y:q(.76*x,.76*y)),gold)
    # Back yoke is a narrow V, not a second rank badge.
    for sign in (-1.,1.):
        surface_polyline(ctx,pt,shell,[(180.+sign*56.,fig.y_sh+.044*T),
                         (180.+sign*36.,fig.y_sh+.092*T),(180.,fig.y_sh+.18*T)],facing,FINE*3.)
        surface_polyline(ctx,pt,shell,[(180.+sign*56.,fig.y_sh+.051*T),
                         (180.+sign*36.,fig.y_sh+.099*T),(180.,fig.y_sh+.188*T)],gold,FINE*.85)
    # Slim welt pockets suggest a tailored civil-service coat, not armor.
    py=fig.y_sh+.52*T
    if py+.018*T<bottom:
        for sign in (-1.,1.):
            surface_polyline(ctx,pt,shell,[(sign*38.,py),(sign*56.,py-.024*T)],shade(o.outer_color,.44),FINE*2.5)
            surface_polyline(ctx,pt,shell,[(sign*38.,py-.012*T),(sign*56.,py-.036*T)],light(o.outer_color,.16),FINE*.85)
    parts=[Part('registrar_facings','torso',33.48,pt.els,'Manifest Office coat facings')]
    neck=fig.neck.shell(.63*k)
    lo=max(neck.top,fig.chin+.055*hh)
    hi=min(neck.bottom,fig.y_nb+.6*k)
    if hi>lo:
        pt=ctx.new()
        shaded_region(ctx,pt,neck,lo,hi,shade(o.outer_color,.16),lit=True)
        surface_polyline(ctx,pt,neck,[(a,lo+.025*hh) for a in range(-180,181,4)],gold,FINE*1.55)
        for sign in (-1.,1.):
            surface_polyline(ctx,pt,neck,[(sign*9.,lo+.035*hh),(sign*7.,hi-.02*hh)],o.top_color,FINE*1.6)
        parts.append(Part('registrar_collar','torso',33.57,pt.els,'Civil service stand collar'))
    for depth,side,_ in SIDES:
        for upper in (True,False):
            arm=outer_sleeve_profile(ctx,side,upper)
            if arm is None:
                continue
            sleeve=arm.shell(.15*k,.15*k)
            pt=ctx.new()
            if upper:
                tube3(ctx,pt,sleeve.a,sleeve.b,sleeve.r0,sleeve.r1,light(o.outer_color,.12),
                      profile=sleeve,span=(.015,.13),round_a=True,round_b=False)
                pt.line(sleeve.outline(ctx.view,.015,.13,round_a=True,round_b=False).end_cap,
                        gold,FINE*1.35,smooth=False)
            else:
                pt.flat([sleeve.outline(ctx.view,.80,.96,round_a=False,round_b=False).polygon],facing)
                for lo,hi in ((.80,.826),(.929,.956)):
                    pt.flat([sleeve.outline(ctx.view,lo,hi,round_a=False,round_b=False).polygon],gold)
            bone=f'{depth}_arm_{"u" if upper else "l"}'
            parts.append(Part(f'{bone}_registrar_trim',bone,zmap[bone]+.74,pt.els,'Civil service sleeve facing'))
    return parts


# Folio dimensions in its own cover coordinates (cm at reference scale).
_FOLIO_X = (-8.6, 12.8)
_FOLIO_Y = (-29., 1.8)
_FOLIO_D = (-1.8, 1.8)


def _folio_geometry(fig, view):
    """Physical hand, grip track and cover-to-body transform for this folio."""
    from ...chargen.draw import grip_point

    # A mirrored authoring view is flipped at publication. Reflect the
    # item into its other pre-flip grip to preserve physical handedness.
    side,depth=('left','far') if view.mirrored else ('right','near')
    lateral=-1. if view.mirrored else 1.
    g=grip_point(fig,side)
    k=fig.k
    # The upper binding corner sits inside the grasp. With the old bottom
    # edge in the fist, the cover ran up over the sleeve and the wrist was
    # hidden, leaving a seemingly detached hand painted over the cover.
    grip_x = _FOLIO_X[0] + 3.
    grip_y = _FOLIO_Y[0] + 1.5

    def point(x,y,d):
        x -= grip_x
        y -= grip_y
        return (g[0]+lateral*k*(.68*x+.10*y-.733*d),
                g[1]+k*(-.15*x+.989*y),
                g[2]+k*(.733*x+.11*y+.68*d))

    return side, depth, point


def manifest_folio(ctx, zmap):
    """Indexed document folio, carried by its upper binding corner.

    The cover hangs below the fingers, leaving the wrist and cuff visible.
    The book remains below the gripping hand in their shared depth group,
    so the fingers wrap over the binding even as the arm changes depth.
    Front/back covers, paper edge and spine are physical projected faces;
    the same grip visibility channel hides the book when the hand opens.
    """
    _,depth,point = _folio_geometry(ctx.fig, ctx.view)
    pt=ctx.new()
    def p(x,y,d):return ctx.p(point(x,y,d))
    def face(coords,color):
        pt.region([[p(*v) for v in coords]],color,outline=FINE*.85)
    cover='#394563'; spine='#50384a'; paper='#e6dac1'; gold='#d1aa62'
    x0,x1 = _FOLIO_X
    y0,y1 = _FOLIO_Y
    back,front = _FOLIO_D
    # Painter-sort the six faces of the box and embellish each one directly
    # after its face, so a more distant cover cannot overwrite the spine.
    faces=[('front',[(x0,y0,front),(x1,y0,front),(x1,y1,front),(x0,y1,front)],cover),
           ('back',[(x0,y0,back),(x1,y0,back),(x1,y1,back),(x0,y1,back)],shade(cover,.12)),
           ('top',[(x0,y0,back),(x1,y0,back),(x1,y0,front),(x0,y0,front)],paper),
           ('bottom',[(x0,y1,back),(x1,y1,back),(x1,y1,front),(x0,y1,front)],shade(paper,.24)),
           ('spine',[(x0,y0,back),(x0,y0,front),(x0,y1,front),(x0,y1,back)],spine),
           ('edge',[(x1,y0,back),(x1,y0,front),(x1,y1,front),(x1,y1,back)],paper)]
    def face_depth(entry):return sum(ctx.view.depth(point(*v)) for v in entry[1])/4
    for kind,coords,col in sorted(faces,key=face_depth):
        face(coords,col)
        if kind in ('front','back'):
            d=front if kind=='front' else back
            # Inset ruling and bound corners on both covers.
            rect=[p(x0+1.4,y0+1.8,d),p(x1-1.4,y0+1.8,d),p(x1-1.4,y1-1.8,d),p(x0+1.4,y1-1.8,d)]
            pt.line(rect+[rect[0]],gold,FINE*.75,smooth=False)
            pt.flat([[p(x0,y0,d),p(x0+2.8,y0,d),p(x0+2.8,y1,d),p(x0,y1,d)]],spine)
            for y in (y0+2.,y1-2.):
                pt.line([p(x0+.3,y,d),p(x0+2.5,y,d)],gold,FINE*1.1,smooth=False)
            if kind=='front':
                pt.flat(polygons(lambda x,y:p(3.+4.25*x,-16.0+4.25*y,d)),gold)
                # Blank title plate and red document seal, no tiny fake text.
                pt.region([[p(-2.,-24.8,d),p(9.,-24.8,d),p(9.,-21.5,d),p(-2.,-21.5,d)]],paper,outline=FINE*.55)
                pt.line([p(0,-23.1,d),p(7,-23.1,d)],'#84745e',FINE*.65,smooth=False)
                pt.region([[p(8.8,-10.,d),p(12.8,-10.,d),p(12.8,-6.4,d),p(8.8,-6.4,d)]],spine,outline=FINE*.6)
                seal=[p(9.1+1.25*x,-8.2+1.25*y,d) for x,y in ((0,-1),(.8,-.5),(1,.4),(0,1),(-1,.4),(-.8,-.5))]
                pt.region([seal],'#a24742',outline=FINE*.55)
        elif kind in ('top','edge','bottom'):
            for d in (-.85,.25,.95):
                if kind=='edge': line=[p(x1,y0+.55,d),p(x1,y1-.55,d)]
                else:
                    y=y0 if kind=='top' else y1
                    line=[p(x0+.55,y,d),p(x1-.55,y,d)]
                pt.line(line,'#aa9c83',FINE*.55,smooth=False)
    # Three index tabs rise from the paper block; their back and front use
    # the same geometry. Tabs are above the covers, not pasted on the torso.
    for x,h,col in ((-2.0,2.3,'#bb9965'),(3.2,3.6,'#e6d9b7'),(8.1,2.5,'#a85b50')):
        pt.region([[p(x,y0+.10,0),p(x,y0-h,0),p(x+3.2,y0-h,0),p(x+3.2,y0+.10,0)]],col,outline=FINE*.7)
    return [Part('manifest_folio',f'{depth}_grip',zmap[f'{depth}_arm_hand']-.2,pt.els,
                 'Sealed indexed manifest folio',opacity=f'{depth}_hand_vis',opacity_default=1)]


GEAR={'authority_registrar_dress':registrar_dress,
      'authority_manifest_folio':manifest_folio,
      'authority_diplomatic_stole':diplomatic_stole,
      'authority_woven_headband':woven_headband,
      'authority_inspector_dress':inspector_dress,
      'authority_commissioner_mantle':commissioner_mantle,
      'authority_delta_earrings':delta_earrings,
      **_gatewright_gear.GEAR,
      **_authority_state_gear.GEAR}
