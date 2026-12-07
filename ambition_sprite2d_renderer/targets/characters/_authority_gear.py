"""Gate Authority uniform kit, fitted to the shared humanoid figure.

All trim, plates and pouches are bilateral. The head, torso and limb armor
ride the existing rig bones, rather than a second costume skeleton. Weapon
art is deliberately separate from the uniform and uses ordinary item sockets.
"""
from __future__ import annotations

import math
from functools import partial

from ...chargen.drawkit import Ctx, Part, SIDES, shaded_region, surface_polyline, tube3
from ...chargen.garment import outer_shell
from ...chargen.geometry import hull, lerp, smoothstep, wrap180
from ...chargen.wear import foot_points, outer_sleeve_profile
from ...chargen.limbs import arm_profile, calf_profile, thigh_profile
from ...chargen.svgout import FINE, light, shade

NAVY = '#273756'
PLATE = '#4e5c77'
FACE_PLATE = '#65738b'
SHADOW_PLATE = '#354158'
RIM = '#7a879a'
DARK = '#202639'
GOLD = '#d6b363'
GOLD_LIGHT = '#f4d996'
STRAP = '#343c4c'


def _panel(ctx, pt, shell, center, top, bottom, width, color, bevel=.075):
    """A rounded trapezoidal patch, clipped to the visible clothing surface."""
    def margin(a, y):
        u = (y-top)/(bottom-top)
        # Cut the corners rather than drawing a projected rectangle through a
        # curved body. The cut is in object space, not in screen space.
        return min(u, 1.-u, (width-abs(wrap180(a-center)))/90.,
                   (width-abs(wrap180(a-center)))/90.+min(u,1.-u)-bevel)
    shaded_region(ctx, pt, shell, top, bottom, color, margin, lit=True, shade_frac=.19)


def _badge(ctx, pt, shell, center, y, size):
    """The Gate Authority seal: oval ring with a vertical threshold bar."""
    if ctx.view.facing(center) < .22:
        return
    f = ctx.fig.T
    def ring(r):
        return [ctx.p(shell.point(center+size*r*math.cos(t), y+.055*f*r*math.sin(t), .22))
                for t in (i*math.tau/32 for i in range(32))]
    pt.region([ring(1)], GOLD, outline=FINE*.7)
    pt.flat([ring(.70)], DARK)
    surface_polyline(ctx,pt,shell,[(center,y-.065*f),(center,y+.065*f)],GOLD_LIGHT,FINE*1.5)


def _limb_point(ctx, profile, t, a, pad=.0):
    """Project a point on the same local cross-section as a limb shell."""
    lateral, depth=profile.frame
    r,d=profile.radii(t)
    u=math.radians(a)
    off=ctx.view.project(tuple((r+pad)*math.cos(u)*l+(d+pad)*math.sin(u)*z
                              for l,z in zip(lateral,depth)))
    x,y=profile.center(ctx.view,t)
    return (x+off[0],y+off[1])


def _limb_facing(ctx,profile,a):
    l,z=profile.frame; u=math.radians(a)
    return ctx.view.depth(tuple(math.cos(u)*x+math.sin(u)*y for x,y in zip(l,z)))


def _limb_inset(ctx,pt,profile,center,span,width,color):
    """Chamfered plate inset. Clip it to the visible limb half."""
    start,end=span; bevel=.12*(end-start); runs=[];run=[]
    for i in range(29):
        u=2.*i/28.-1.; a=center+width*u
        if _limb_facing(ctx,profile,a)>.12:
            run.append((a,bevel*abs(u)**4))
        elif run:
            runs.append(run);run=[]
    if run:runs.append(run)
    for run in runs:
        if len(run)<2:continue
        top=[_limb_point(ctx,profile,start+b,a,.10*ctx.fig.k) for a,b in run]
        bottom=[_limb_point(ctx,profile,end-b,a,.10*ctx.fig.k) for a,b in run]
        pt.region([top+bottom[::-1]],color,outline=FINE*.55)
        pt.line(top,light(color,.33),FINE*.90,smooth=False)
        pt.line(bottom,shade(color,.36),FINE*.75,smooth=False)


def _shoulder_seal(ctx,pt,profile,side,t):
    center=180. if side=='right' else 0.
    if min(_limb_facing(ctx,profile,center+a) for a in (-20.,0.,20.))<.28:return
    def ring(r):
        return [_limb_point(ctx,profile,t+.040*r*math.sin(u),center+20.*r*math.cos(u),.16*ctx.fig.k)
                for u in (math.tau*i/24 for i in range(24))]
    pt.flat([ring(1.)],GOLD)
    pt.flat([ring(.64)],DARK)
    pt.line([_limb_point(ctx,profile,t+u,center,.20*ctx.fig.k) for u in (-.047,.047)],GOLD_LIGHT,FINE*.75)


def _boot_trim(ctx,zmap,heavy=False):
    """Narrow identification trim on the articulated boot cuff."""
    fig=ctx.fig; parts=[]
    for depth,side,_ in SIDES:
        calf=calf_profile(fig,side)
        if calf is None:continue
        chunky=fig.spec.outfit.shoe_style=='chunky'
        profile=calf.shell(2.91,3.02) if chunky else calf.shell(1.49,1.49)
        span=(.445,.485) if chunky else (.435,.47)
        # The heavy greave covers the cuff, but the boot remains visible
        # below it. Trim the actual boot shaft in that case.
        if heavy:
            profile=calf.shell(2.26,2.41);span=(.87,.90)
        pt=ctx.new();edge=profile.outline(ctx.view,*span,round_a=False,round_b=False)
        pt.flat([edge.polygon],GOLD)
        bone=f'{depth}_leg_l'
        parts.append(Part(f'{bone}_authority_boot_trim',bone,zmap[bone]+.63,pt.els,'Issued boot identification trim'))
    return parts


def _armor(ctx: Ctx, zmap: dict[str,float], role: str) -> list[Part]:
    fig=ctx.fig; heavy=role=='heavy'; cadet=role=='cadet'; patrol=role in ('patrol','cadet','diagnostics'); ops=role=='ops'
    shell=outer_shell(ctx).shell((2.45 if heavy else .85 if patrol else 1.15)*fig.k)
    top=fig.y_sh+.065*fig.T
    bottom=fig.y_belt-.018*fig.T
    def yy(u): return lerp(top,bottom,u)
    pt=ctx.new()
    def margin(a,y):
        u=(y-top)/(bottom-top)
        a=abs(wrap180(a)); width=lerp(48.,85. if heavy else 76.,smoothstep(.0,.48,u))
        return min((width-min(a,180.-a))/90.,u,1.-u)
    shaded_region(ctx,pt,shell,top,bottom,DARK,margin,lit=True)
    panel_shell=shell.shell(.28*fig.k)
    # A substantial upper breastplate, then smaller articulated abdominal
    # segments over the issued tunic. Patrol armor is deliberately shorter.
    for center in (0.,180.):
        width=64. if heavy else 56. if not patrol else 42. if cadet else 49.
        _panel(ctx,pt,panel_shell,center,yy(.055),yy(.52 if heavy else .46),width,PLATE,.12)
        if heavy:
            # Inset face and lower bevel on the molded breastplate.
            _panel(ctx,pt,panel_shell,center,yy(.095),yy(.455),width-9.,FACE_PLATE,.13)
            surface_polyline(ctx,pt,panel_shell,[(center-width+8,yy(.41)),(center-width*.53,yy(.49)),(center+width*.53,yy(.49)),(center+width-8,yy(.41))],SHADOW_PLATE,FINE*2.)
            surface_polyline(ctx,pt,panel_shell,[(center-width*.78,yy(.23)),(center-width*.28,yy(.105)),(center,yy(.20)),(center+width*.28,yy(.105)),(center+width*.78,yy(.23))],RIM,FINE*1.2)
            for sign in (-1.,1.):
                surface_polyline(ctx,pt,panel_shell,[(center+sign*10,yy(.20)),(center+sign*24,yy(.31)),(center+sign*37,yy(.44))],SHADOW_PLATE,FINE*1.65)
        surface_polyline(ctx,pt,panel_shell,[(center-width+8,yy(.18)),(center-width*.62,yy(.09)),(center+width*.62,yy(.09)),(center+width-8,yy(.18))],RIM,FINE*1.0)
        _badge(ctx,pt,panel_shell,center,yy(.27),17. if heavy else 14.)
        if heavy:
            for sign in (-1.,1.):
                _panel(ctx,pt,panel_shell,center+sign*43.,yy(.19),yy(.34),4.,DARK,.025)
        if not patrol:
            for u0,u1,w in ((.53,.70,58.),(.73,.91,52.)):
                _panel(ctx,pt,panel_shell,center,yy(u0),yy(u1),w,PLATE if heavy else NAVY,.09)
                surface_polyline(ctx,pt,panel_shell,[(center-w+7,yy(u0+.04)),(center,yy(u0+.035)),(center+w-7,yy(u0+.04))],RIM,FINE*.75)
        # Equipment straps run from the outer chest toward the center of
        # the waist. The gold tracer makes the issued harness identifiable.
        for sign in (() if cadet else (-1.,1.)):
            path=[(center+sign*55,yy(.10)),(center+sign*66,yy(.46)),(center+sign*36,yy(.92))]
            surface_polyline(ctx,pt,panel_shell,path,STRAP,FINE*4.5)
            surface_polyline(ctx,pt,panel_shell,path,GOLD,FINE*1.65)
    # Waist belt and molded utility pouches with inset flaps and clasps.
    belt=outer_shell(ctx).shell(1.6*fig.k if heavy else 1.15*fig.k)
    by=fig.y_belt; T=fig.T
    shaded_region(ctx,pt,belt,by-.045*T,by+.055*T,STRAP,lit=True,shade_frac=.12)
    _panel(ctx,pt,belt.shell(.35*fig.k),0.,by-.044*T,by+.052*T,11.,GOLD,.05)
    _panel(ctx,pt,belt.shell(.42*fig.k),0.,by-.026*T,by+.029*T,7.,DARK,.04)
    pouch_shell=belt.shell(1.0*fig.k if heavy else .82*fig.k)
    for a in ((-99.,99.) if cadet else (-145.,-99.,-36.,36.,99.,145.)):
        if ops and abs(a)>120.:continue
        _panel(ctx,pt,pouch_shell,a,by-.053*T,by+.105*T,15.,STRAP,.08)
        _panel(ctx,pt,pouch_shell.shell(.12*fig.k),a,by-.045*T,by+.009*T,14.,PLATE,.07)
        _panel(ctx,pt,pouch_shell.shell(.2*fig.k),a,by-.015*T,by+.020*T,3.5,GOLD,.04)
    parts=[Part('authority_vest','torso',33.4,pt.els,'Duty armor, harness and equipment belt')]
    for depth,side,_ in SIDES:
        shapes=[('arm_u',arm_profile(fig,side,True),(.012,.45 if heavy else .31 if not patrol else .22),4.8 if heavy else 1.6),
                ('arm_l',arm_profile(fig,side,False),(.20,.94),3.0 if heavy else 1.25),
                ('leg_l',calf_profile(fig,side),(.025,.90 if heavy else .34),3.1 if heavy else 1.30)]
        if heavy:
            shapes.append(('leg_u',thigh_profile(fig,side),(.30,.68),1.9))
        for suffix,profile,span,ease in shapes:
            if profile is None or (patrol and suffix=='leg_l') or (cadet and suffix=='arm_l'):continue
            pt=ctx.new(); base=profile.shell(ease*fig.k,ease*fig.k)
            start,end=span
            tube3(ctx,pt,base.a,base.b,base.r0,base.r1,DARK,profile=base,span=span,round_a=True,round_b=False)
            main=profile.shell((ease+.28)*fig.k,(ease+.16)*fig.k)
            cut=start+(end-start)*.83
            tube3(ctx,pt,main.a,main.b,main.r0,main.r1,PLATE,profile=main,span=(start,cut),round_b=False)
            # Plate lip and narrow gold identification band, conforming to
            # the same cross-section as the hard shell.
            edge=main.outline(ctx.view,start,cut,round_a=True,round_b=False)
            pt.line(edge.end_cap,GOLD if suffix in ('arm_u','arm_l') else RIM,FINE*1.5,smooth=False)
            if suffix=='arm_u':
                if heavy:
                    # Two overlapping angular shoulder scales on the same arm.
                    upper=profile.shell((ease+1.0)*fig.k,(ease+.28)*fig.k)
                    tube3(ctx,pt,upper.a,upper.b,upper.r0,upper.r1,FACE_PLATE,
                          profile=upper,span=(start,.245),round_b=False)
                    lip=upper.outline(ctx.view,start,.245,round_a=True,round_b=False)
                    pt.line(lip.end_cap,SHADOW_PLATE,FINE*2.,smooth=False)
                    pt.line(upper.outline(ctx.view,start,.21,round_b=False).end_cap,GOLD,FINE*1.8,smooth=False)
                    _limb_inset(ctx,pt,upper,90.,(start+.015,.17),60.,SHADOW_PLATE)
                    _limb_inset(ctx,pt,upper,180. if side=='right' else 0.,(start+.05,.20),32.,light(PLATE,.15))
                _limb_inset(ctx,pt,main,180. if side=='right' else 0.,(start+.05,.19 if heavy else cut-.025),53.,light(PLATE,.10))
                _shoulder_seal(ctx,pt,upper if heavy else main,side,.12 if heavy else (start+cut)*.5)
            elif heavy:
                # Front and outer plates retain their own material edges
                # when the limbs turn; no rings painted across the knees.
                _limb_inset(ctx,pt,main,90.,(start+.035,cut-.025),54.,light(PLATE,.13))
                _limb_inset(ctx,pt,main,180. if side=='right' else 0.,(start+.07,cut-.04),35.,shade(PLATE,.12))
                if suffix=='leg_l':
                    # The knee cap and shin plate have distinct edges.
                    knee=profile.shell((ease+.55)*fig.k,(ease+.55)*fig.k)
                    _limb_inset(ctx,pt,knee,90.,(start+.025,start+.235),49.,FACE_PLATE)
                    _limb_inset(ctx,pt,main,90.,(start+.30,cut-.025),39.,SHADOW_PLATE)
                    _limb_inset(ctx,pt,main,90.,(start+.35,cut-.055),24.,light(PLATE,.17))
                elif suffix=='arm_l':
                    _limb_inset(ctx,pt,main,180. if side=='right' else 0.,(.35,.67),24.,FACE_PLATE)
            bone=f'{depth}_{suffix}'
            parts.append(Part(f'{bone}_authority_armor',bone,zmap[bone]+.60,pt.els,'Articulated Authority armor'))
    return parts+(_heavy_boots(ctx,zmap)+_neck_guard(ctx) if heavy else [])+([] if cadet else _boot_trim(ctx,zmap,heavy))


def _neck_guard(ctx):
    """Padded seal with a flared armor collar attached to the torso."""
    fig=ctx.fig; k=fig.k; pt=ctx.new()
    top=max(fig.neck.top,fig.chin+.065*fig.hh)
    bottom=min(fig.neck.bottom,fig.y_nb+.6*k)
    if bottom<=top:return []
    neck=fig.neck.shell(1.65*k)
    shaded_region(ctx,pt,neck,top,bottom,DARK,lit=True)
    for u in (.18,.48,.77):
        y=lerp(top,bottom,u)
        surface_polyline(ctx,pt,neck,[(a,y) for a in range(-180,181,5)],SHADOW_PLATE,FINE*1.5)
    collar=fig.neck.shell(2.65*k)
    y=lerp(top,bottom,.70)
    shaded_region(ctx,pt,collar,y,bottom,PLATE,lit=True)
    surface_polyline(ctx,pt,collar,[(a,y+.22*k) for a in range(-180,181,5)],RIM,FINE*1.0)
    return [Part('authority_neck_guard','torso',33.55,pt.els,'Armored neck seal')]


def _heavy_boots(ctx,zmap):
    """Armored toe and heel on the existing boot surface and foot track."""
    fig=ctx.fig; k=fig.k; parts=[]
    for depth,side,_ in SIDES:
        sole,top,collar=foot_points(fig,side,1.14)
        pt=ctx.new()
        # Only cover the forward vamp, not the full sole. Keep ground contact.
        cap=[(x,y-.9*k,z) for x,y,z in top[6:]]
        lower=[(x,y-2.7*k,z) for x,y,z in sole[6:]]
        pt.region([hull(ctx.p(q) for q in cap+lower)],SHADOW_PLATE,outline=FINE*.80)
        pt.region([hull(ctx.p(q) for q in cap)],PLATE,outline=FINE*.55)
        # Toe ridges are on the actual curved upper surface.
        for idx in (0,2):
            pt.line([ctx.p(q) for q in cap[idx:idx+2]],RIM if idx==0 else light(PLATE,.18),FINE*.80)
        # Heel guard remains separate from the toe and rotates with the foot.
        heel=[(x,y-.35*k,z) for x,y,z in top[:4]]
        lower=[(x,y-2.7*k,z) for x,y,z in sole[:4]]
        pt.region([hull(ctx.p(q) for q in heel+lower)],SHADOW_PLATE,outline=FINE*.75)
        bone=f'{depth}_leg_foot'
        parts.append(Part(f'{depth}_authority_boot_cap',bone,zmap[bone]+.85,pt.els,'Armored boot toe and heel'))
    return parts


def field_kit(ctx,zmap):
    return _armor(ctx,zmap,'enforcement')


def patrol_kit(ctx,zmap):
    return _armor(ctx,zmap,'patrol')


def heavy_kit(ctx,zmap):
    return _armor(ctx,zmap,'heavy')


def cadet_kit(ctx,zmap):
    return _armor(ctx,zmap,'cadet')


def ops_kit(ctx,zmap,*,pack=True):
    """Gate instruments and controls. The field pack is optional."""
    parts=_armor(ctx,zmap,'ops' if pack else 'diagnostics')
    fig=ctx.fig; T=fig.T; k=fig.k
    shell=outer_shell(ctx)
    top=fig.y_sh+.075*T; bottom=fig.y_belt-.075*T
    y=(top+bottom)*.5
    back=shell.point(180.,y)[2]
    # A rectangular instrument housing with the harness fitted to the same
    # torso. Mount it on the back, not a screen-relative shoulder.
    width=15.0*k; depth=9.0*k
    z0=back+1.5*k; z1=back-depth
    def box(w,ya,yb,za,zb,color):
        p=[(-w,ya,za),(w,ya,za),(w,yb,za),(-w,yb,za),(-w,ya,zb),(w,ya,zb),(w,yb,zb),(-w,yb,zb)]
        faces=[((0,1,2,3),shade(color,.22)),((4,5,6,7),color),((0,1,5,4),light(color,.23)),((3,2,6,7),shade(color,.35)),((0,4,7,3),shade(color,.15)),((1,5,6,2),light(color,.12))]
        for face,col in sorted(faces,key=lambda f:sum(ctx.view.depth(p[i]) for i in f[0])/4):
            pt.region([[ctx.p(p[i]) for i in face]],col,outline=FINE*.75)
    pt=ctx.new()
    box(width,top,bottom,z0,z1,NAVY)
    # Molded top and bottom bumpers. The small steps give the enclosure
    # thickness without introducing a second torso skeleton.
    box(width+.65*k,top-.8*k,top+2.8*k,z0,z1-.65*k,SHADOW_PLATE)
    box(width+.65*k,bottom-2.6*k,bottom+.4*k,z0,z1-.65*k,SHADOW_PLATE)
    if ctx.view.c<-.10:
        # A dark inset panel and bright status ring on the rear face.
        inset=[(-width*.78,top+.08*T,z1-.1*k),(width*.78,top+.08*T,z1-.1*k),(width*.78,bottom-.06*T,z1-.1*k),(-width*.78,bottom-.06*T,z1-.1*k)]
        pt.region([[ctx.p(q) for q in inset]],DARK,outline=FINE*.75)
        def ring(r):return [ctx.p((r*math.cos(t),y+r*math.sin(t),z1-.2*k)) for t in (math.tau*i/32 for i in range(32))]
        pt.flat([ring(4.6*k)],GOLD);pt.flat([ring(3.4*k)],DARK)
        pt.line([ctx.p((0,y-5*k,z1-.25*k)),ctx.p((0,y+5*k,z1-.25*k))],GOLD_LIGHT,FINE*1.6)
        for sign in (-1.,1.):
            for i in range(3):
                cy=top+.11*T+i*.044*T
                pt.line([ctx.p((sign*width*.60,cy,z1-.2*k)),ctx.p((sign*width*.35,cy,z1-.2*k))],RIM,FINE*.85)
    # Side instrument rails use the same torso mount as the housing.
    for sign in (-1.,1.):
        x=sign*(width+1.6*k)
        if ctx.view.depth((x,0.,z1))<ctx.view.depth((0.,0.,back)) and ctx.view.c>0:continue
        a=(x,top+.02*T,z1+1.3*k); b=(x,bottom-.04*T,z1+1.3*k)
        tube3(ctx,pt,a,b,2.6*k,2.6*k,STRAP,round_a=True,round_b=True)
        tube3(ctx,pt,(x,top+.07*T,a[2]),(x,bottom-.10*T,a[2]),1.55*k,1.55*k,GOLD,round_a=False,round_b=False)
        for u in (.12,.82):
            ya=lerp(top,bottom,u)
            tube3(ctx,pt,(x,ya-1.2*k,a[2]),(x,ya+1.2*k,a[2]),2.75*k,2.75*k,PLATE,round_a=False,round_b=False)
    # In rear views the pack covers the vest; in front and side views the
    # torso masks it. The arms retain the ordinary near/far order.
    if pack:
        parts.append(Part('authority_gate_pack','torso',34.2 if ctx.view.c<-.10 else 24.0,pt.els,'Gate diagnostic pack'))
    # A compact chest control panel is fixed to the harness; the handheld
    # diagnostic is a separate item and is not part of the uniform.
    pt=ctx.new(); chest=shell.shell(2.2*k)
    for sign in (-1.,1.):
        _panel(ctx,pt,chest,sign*43.,fig.y_sh+.16*T,fig.y_sh+.28*T,11.,DARK,.07)
        _panel(ctx,pt,chest,sign*43.,fig.y_sh+.18*T,fig.y_sh+.205*T,7.,GOLD_LIGHT,.02)
        _panel(ctx,pt,chest,sign*43.,fig.y_sh+.222*T,fig.y_sh+.247*T,7.,GOLD,.02)
        _panel(ctx,pt,chest,sign*28.,fig.y_sh+.23*T,fig.y_sh+.31*T,7.,shade(NAVY,.12),.06)
    parts.append(Part('authority_ops_controls','torso',33.6,pt.els,'Harness controls'))
    return parts


def officer_kit(ctx,zmap,*,ceremonial=True):
    """Gold braid and shoulder boards on the existing fitted service jacket."""
    fig=ctx.fig
    shell=outer_shell(ctx).shell(.20*fig.k)
    pt=ctx.new()
    top=fig.y_sh+.10*fig.T
    for sign in (-1.,1.):
        surface_polyline(ctx,pt,shell,[(sign*16,top),(sign*22,top+.12*fig.T),(sign*8,top+.27*fig.T)],GOLD,FINE*1.6)
    _badge(ctx,pt,shell,0.,top+.36*fig.T,12.)
    # A formal waist belt over the coat, with a gate-ring buckle.
    by=fig.y_belt; T=fig.T
    belt=shell.shell(.35*fig.k)
    shaded_region(ctx,pt,belt,by-.042*T,by+.045*T,DARK,lit=True)
    _panel(ctx,pt,belt.shell(.20*fig.k),0.,by-.042*T,by+.045*T,13.,GOLD,.045)
    _panel(ctx,pt,belt.shell(.30*fig.k),0.,by-.024*T,by+.025*T,8.,DARK,.045)
    # A symmetrical ceremonial harness over the fitted service coat.
    for center in ((0.,180.) if ceremonial else (0.,)):
        for sign in (-1.,1.):
            path=[(center+sign*48,top+.015*fig.T),(center+sign*36,top+.22*fig.T),(center+sign*25,top+.42*fig.T),(center+sign*8,fig.y_belt-.01*fig.T)]
            surface_polyline(ctx,pt,shell,path,DARK,FINE*5.4)
            surface_polyline(ctx,pt,shell,path,GOLD,FINE*3.8)
    # Two arcs of dress braid beneath the shoulder board.
    for off in ((0.,.035) if ceremonial else (0.,)):
        for sign in (-1.,1.):
            pts=[(sign*(39.-34*i/20),top+(.02+off+.13*math.sin(math.pi*i/20))*fig.T) for i in range(21)]
            surface_polyline(ctx,pt,shell,pts,GOLD_LIGHT,FINE*1.35)
    # Symmetric horizontal rank bands, kept on sleeves, not on the hands.
    parts=[Part('authority_officer_trim','torso',33.4,pt.els,'Service jacket braid and badge')]
    for depth,side,_ in SIDES:
        for upper,spans in ((True,((.04,.20),)),(False,((.69,.75),(.81,.87)))):
            arm=arm_profile(fig,side,upper)
            if arm is None:continue
            plate=arm.shell(.95*fig.k,.95*fig.k)
            pt=ctx.new()
            for span in spans:
                tube3(ctx,pt,plate.a,plate.b,plate.r0,plate.r1,GOLD,profile=plate,span=span,round_a=False,round_b=False)
                if upper and ceremonial:
                    board=arm.shell(1.85*fig.k,1.65*fig.k)
                    tube3(ctx,pt,board.a,board.b,board.r0,board.r1,GOLD,profile=board,span=(.015,.16),round_a=True,round_b=False)
                    _limb_inset(ctx,pt,board,180. if side=='right' else 0.,(.045,.135),60.,GOLD_LIGHT)
            bone=f'{depth}_arm_{"u" if upper else "l"}'
            parts.append(Part(f'{bone}_authority_rank',bone,zmap[bone]+.55,pt.els,'Gold service rank braid'))
    return parts+_boot_trim(ctx,zmap)


# Rank is independent of the duty kit. Marks are on the same part of the
# sleeve for patrol, technical, armored and command uniforms.
RANKS = ('cadet','trooper','senior_trooper','sergeant','lieutenant','captain','commander')


def rank_kit(ctx, zmap, *, rank):
    """Apply the rank patch to the outer sleeves of an issued uniform."""
    level=RANKS.index(rank)
    fig=ctx.fig
    parts=[]
    for depth,side,_ in SIDES:
        profile=outer_sleeve_profile(ctx,side,True)
        if profile is None:
            continue
        # Place below the longest shoulder plate. Use the actual jacket
        # surface so the patch cannot float above a light uniform.
        profile=profile.shell(.22*fig.k,.22*fig.k)
        lateral=180. if side=='right' else 0.
        pt=ctx.new()
        # A broad patch spans the outer arm. It remains visible in oblique
        # views, unlike a narrow decal on a single screen-facing plane.
        _limb_inset(ctx,pt,profile,lateral,(.47,.83),76.,DARK)
        def stroke(points,color=GOLD,width=2.0):
            # Sample the curved surface, and stop each line at its horizon.
            run=[]
            def flush():
                if len(run)>1:
                    pt.line(run,color,FINE*width,smooth=False)
                run.clear()
            for (a,t),(b,u) in zip(points,points[1:]):
                for i in range(9):
                    f=i/8
                    ang=lateral+lerp(a,b,f)
                    if _limb_facing(ctx,profile,ang)>.16:
                        run.append(_limb_point(ctx,profile,lerp(t,u,f),ang,.16*fig.k))
                    else:
                        flush()
            flush()
        # Short gold edge at the patch top identifies the issued cloth.
        stroke([(-55.,.50),(55.,.50)],GOLD,2.2 if level>=3 else 1.1)
        if level==0:
            # Recruit: a silver training tab, no gold rank bars.
            stroke([(-35.,.65),(35.,.65)],RIM,2.2)
        elif level in (1,2):
            for i in range(level):
                t=.66+(i-(level-1)*.5)*.095
                stroke([(-54.,t),(54.,t)],GOLD_LIGHT,2.7)
        elif level==3:
            for t in (.59,.71):
                stroke([(-54.,t+.065),(0.,t),(54.,t+.065)],GOLD_LIGHT,2.8)
        else:
            # Commissioned ranks use gate-shaped pips, not enlisted bars.
            # Arrange the pips vertically so the count is not lost when
            # the arm turns away from the observer.
            count=level-3
            for i in range(count):
                t=.665+(i-(count-1)*.5)*.092
                stroke([(-21.,t),(0.,t-.040),(21.,t),(0.,t+.040),(-21.,t)],GOLD_LIGHT,2.1)
            if level==6:
                stroke([(-55.,.805),(55.,.805)],GOLD,1.8)
        if pt.els:
            bone=f'{depth}_arm_u'
            parts.append(Part(f'{bone}_authority_rank_patch',bone,zmap[bone]+.72,pt.els,'Authority rank patch'))
    return parts


GEAR={'authority_field_kit':field_kit,'authority_heavy_kit':heavy_kit,'authority_officer_kit':officer_kit,
      'authority_patrol_kit':patrol_kit,'authority_ops_kit':ops_kit,
      'authority_cadet_kit':cadet_kit,'authority_diagnostics_kit':partial(ops_kit,pack=False),
      'authority_field_officer_kit':partial(officer_kit,ceremonial=False),
      **{f'authority_rank_{rank}':partial(rank_kit,rank=rank) for rank in RANKS}}
