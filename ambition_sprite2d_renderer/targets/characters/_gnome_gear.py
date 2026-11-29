"""Projected woodland accessories for chargen. Each is an independent opt-in
piece, with the same local materials in every view. No character ID dispatch.
All geometry is expressed in the head/torso frame and follows its rig bone.
"""
from __future__ import annotations

import math
from typing import Dict, List

from ...chargen.drawkit import Ctx, Part, shaded_region, surface_line, visible
from ...chargen.garment import fitted_top, outer_shell
from ...chargen.geometry import Loft, RingKey, wrap180
from ...chargen.svgout import FINE, light, shade


def _cap_surfaces(ctx):
    fig = ctx.fig
    hh = fig.hh
    # Raise the edge off the brow. The back bend is part of the actual
    # 3D cross sections, so it is much more evident in the side view.
    sit = fig.crown + .185 * hh
    base = fig.skull.section(fig.crown + .26 * hh)
    rx, rf, rb = base.rx + .095*hh, base.rzf + .095*hh, base.rzb + .09*hh

    def ring(h, w, rake=0., asym=0.):
        return RingKey(sit-h*hh, max(.005, rx*w), max(.005,rf*w),
                       max(.005,rb*w), base.cl+asym*hh, base.cz-rake*hh)

    crown = Loft([ring(.75,.018,.44), ring(.72,.12,.41),
                  ring(.63,.28,.32), ring(.49,.55,.20), ring(.31,.83,.09),
                  ring(.12,1.02,.025),ring(-.035,1.0)],shape_preserving=True)
    band = Loft([ring(.105,1.018,.015),ring(.035,1.095),
                 ring(-.045,1.095),ring(-.085,1.015)],shape_preserving=True)
    return sit, crown, band


def _stroke(ctx, pt, shell, landmarks, color, width=FINE, out=.08):
    for run in surface_line(ctx,shell,landmarks,out=out,thresh=.13):
        pt.line(run,color,width,smooth=True)


def _surface_patch(ctx, pt, shell, points, color, *, out=.10, outline=None):
    """Small surface decal, already in projected garment coordinates."""
    if not points or min(ctx.view.facing(a) for a,_ in points) < -.04:
        return
    poly=[ctx.p(shell.point(a,y,out)) for a,y in points]
    pt.region([poly],color,outline=outline,smooth=True)


def _oval(ctx, pt, shell, a, y, ra, ry, fill, out=.12, outline=FINE*.7):
    points=[(a+ra*math.cos(t),y+ry*math.sin(t))
            for t in (math.tau*i/24 for i in range(24))]
    _surface_patch(ctx,pt,shell,points,fill,out=out,outline=outline)


def cap(ctx: Ctx, _zmap: Dict[str,float]) -> List[Part]:
    fig=ctx.fig; hh=fig.hh
    sit, crown, band=_cap_surfaces(ctx)
    col=fig.spec.outfit.hat_color
    pt=ctx.new()
    shaded_region(ctx,pt,crown,crown.top,crown.bottom,col,lit=True,shade_frac=.22)
    # Two seams and small stitches: use a subdued cloth highlight instead
    # of drawing a metal-looking edge. Both sides have the same trim.
    for a in (-72,72,180):
        ys=[sit-hh*v for v in (.16,.24,.32,.40,.48,.56,.62)]
        _stroke(ctx,pt,crown,[(a,y) for y in ys],shade(col,.26),FINE*.7)
        for y in ys[1:-1]:
            _stroke(ctx,pt,crown,[(a-4,y-.009*hh),(a+4,y+.007*hh)],
                    light(col,.44),FINE*.62)
    # Curved compression crease above the rolled brim.
    for a in (-60,60,180):
        _stroke(ctx,pt,crown,[(a-23,sit-.18*hh),(a,sit-.22*hh),
                              (a+24,sit-.18*hh)],shade(col,.18),FINE*.65)
    shaded_region(ctx,pt,band,band.top,band.bottom,shade(col,.12),lit=True)
    _stroke(ctx,pt,band,[(a,sit-.016*hh) for a in range(-180,181,5)],
            light(col,.28),FINE*.72)
    return [Part('gnome_cap','head',58.,pt.els,'Bent felt cap')]


def goggles(ctx: Ctx, _zmap: Dict[str,float]) -> List[Part]:
    fig=ctx.fig; hh=fig.hh
    sit,crown,band=_cap_surfaces(ctx)
    y=sit-.095*hh
    # A leather strap follows the cap. Brass rings are projected onto the
    # crown rather than screen-space circles that turn with the camera.
    pt=ctx.new()
    shaded_region(ctx,pt,crown.shell(.045*hh),y-.045*hh,y+.045*hh,'#694631',lit=True)
    for a in (-22,22):
        if not visible(ctx,a,.26):
            continue
        _oval(ctx,pt,crown,a,y,21,.12*hh,'#bd8c45',out=.09*hh)
        _oval(ctx,pt,crown,a,y,14,.085*hh,'#41474a',out=.105*hh,outline=FINE*.64)
        _stroke(ctx,pt,crown,[(a-9,y-.025*hh),(a-4,y-.045*hh),(a+3,y-.041*hh)],
                '#e7d5a2',FINE*.80,out=.12*hh)
    return [Part('gnome_goggles','head',58.5,pt.els,'Cap goggles')]


def flower(ctx: Ctx, _zmap: Dict[str,float]) -> List[Part]:
    fig=ctx.fig; hh=fig.hh
    sit,crown,_band=_cap_surfaces(ctx)
    pt=ctx.new(); y=sit-.19*hh
    # Matching small sprigs on both sides. They stay readable in profile
    # without changing which side a mirrored sprite wears the ornament on.
    for center in (-49,49):
        if not visible(ctx,center,.28): continue
        for a in (-18,18):
            _surface_patch(ctx,pt,crown,[(center,y),(center+a*.78,y-.08*hh),
                           (center+a*1.7,y-.105*hh),(center+a*1.10,y-.020*hh)],
                           '#9ba75d',out=.055*hh,outline=FINE*.6)
        for i in range(5):
            t=math.tau*i/5
            _oval(ctx,pt,crown,center+8*math.cos(t),y+.049*hh*math.sin(t),
                  7,.043*hh,'#f0e1b7',out=.06*hh,outline=FINE*.45)
        _oval(ctx,pt,crown,center,y,5,.027*hh,'#c99a43',out=.072*hh,outline=FINE*.45)
    return [Part('gnome_flower','head',58.6,pt.els,'Flower sprigs')]


def mantle(ctx: Ctx, zmap: Dict[str,float]) -> List[Part]:
    fig=ctx.fig; o=fig.spec.outfit
    # A short shoulder garment, continuous around the neck, with a shaped
    # embroidered hem. Stops above the elbows and belongs to torso bone.
    _,shirt=fitted_top(ctx)
    shell=shirt.shell(.13*fig.hh)
    top=fig.y_nb-.018*fig.T
    end=fig.y_sh+.25*fig.T
    def hem(a):
        return end+.10*fig.T*math.sin(math.radians(a))**2
    def margin(a,y):
        return min((hem(a)-y)/fig.T, (abs(wrap180(a))-4)/100.)
    pt=ctx.new()
    cloth=o.outer_color
    shaded_region(ctx,pt,shell,top,end+.105*fig.T,cloth,margin,lit=True)
    for dy,color,w in [(0.,o.accent_color,.9),(.035*fig.T,shade(o.accent_color,.20),.6)]:
        for start,stop in [(-175,-8),(8,175)]:
            _stroke(ctx,pt,shell,[(a,hem(a)-.032*fig.T-dy) for a in range(start,stop,5)],color,FINE*w)
    # A simple repeating leaf embroidery placed on the actual surface.
    for a in range(-150,151,30):
        if abs(a)<15: continue
        yy=hem(a)-.105*fig.T
        if not visible(ctx,a,.28): continue
        _stroke(ctx,pt,shell,[(a-8,yy+.035*fig.T),(a,yy),(a+8,yy-.035*fig.T)],o.accent_color,FINE*.68)
        for da,dy in [(-5,-.025),(5,.025)]:
            _surface_patch(ctx,pt,shell,[(a+da-4,yy+dy*fig.T),
                (a+da,yy+(dy-.04)*fig.T),(a+da+5,yy+(dy-.05)*fig.T),
                (a+da+3,yy+(dy+.01)*fig.T)],o.accent_color,outline=FINE*.22)
    # Round clasp at the top of the opening.
    if visible(ctx,0,.3):
        _oval(ctx,pt,shell,0,fig.y_sh+.035*fig.T,8,.057*fig.T,'#b58a48',outline=FINE*.6)
    return [Part('gnome_mantle','torso',33.1,pt.els,'Embroidered shoulder mantle')]


def _waist_shell(ctx):
    o=ctx.fig.spec.outfit
    return (outer_shell(ctx) if o.outer!='none' else fitted_top(ctx)[1]).shell(.035*ctx.fig.hh)


def wide_belt(ctx: Ctx, zmap: Dict[str,float]) -> List[Part]:
    fig=ctx.fig; hh=fig.hh; y=fig.y_belt; shell=_waist_shell(ctx)
    pt=ctx.new(); leather='#5f4230'; brass='#c5a063'
    half=.055*fig.T
    shaded_region(ctx,pt,shell,y-half,y+half,leather,lit=True)
    for dy in (-.72,.72):
        _stroke(ctx,pt,shell,[(a,y+half*dy) for a in range(-180,181,5)],light(leather,.27),FINE*.62)
    if visible(ctx,0,.18):
        def rect(w,h): return [(-w,y-h),(w,y-h),(w,y+h),(-w,y+h)]
        _surface_patch(ctx,pt,shell,rect(14,half*1.05),brass,out=.12*hh,outline=FINE*.72)
        _surface_patch(ctx,pt,shell,rect(8,half*.57),leather,out=.13*hh,outline=FINE*.52)
        _stroke(ctx,pt,shell,[(-8,y),(4,y)],brass,FINE*.92,out=.14*hh)
    # Belt accessories are intentionally drawn on the same torso layer as
    # an untucked tunic belt, so its buckle and pouches move as one.
    return [Part('gnome_wide_belt','torso',33.65,pt.els,'Wide leather belt')]


def _pouches(ctx, herbs):
    fig=ctx.fig; hh=fig.hh; y=fig.y_belt; shell=_waist_shell(ctx)
    pt=ctx.new(); leather='#89613e' if herbs else '#795235'
    for a in (-48,48):
        if not visible(ctx,a,.33): continue
        # Use a local tangent plane on the waist. Project the entire pouch,
        # flap and tools from the same 3D attachment, even in a turn.
        r=math.radians(a); c=shell.point(a,y,.07*hh)
        def at(u,v,d=0):
            return ctx.p((c[0]+hh*(math.cos(r)*u+math.sin(r)*d),
                          c[1]+hh*v,c[2]+hh*(-math.sin(r)*u+math.cos(r)*d)))
        if not herbs:
            # A short, open-ended wrench tucked behind the pouch flap.
            pt.region([[at(-.05,-.025,.03),at(-.05,-.24,.03),at(-.10,-.28,.03),
                         at(-.09,-.34,.03),at(-.04,-.29,.03),at(0,-.33,.03),
                         at(.025,-.26,.03),at(-.015,-.23,.03),at(-.015,-.025,.03)]],
                      '#aca99c',outline=FINE*.68,smooth=True)
        poly=[at(-.145,-.02,.03),at(.13,-.02,.03),at(.16,.19,.05),
              at(.11,.24,.05),at(-.11,.24,.05),at(-.16,.17,.05)]
        pt.region([poly],leather,smooth=True,outline=FINE*.8)
        pt.region([[at(-.145,-.03,.08),at(.135,-.03,.08),at(.14,.075,.08),
                    at(.02,.12,.08),at(-.13,.08,.08)]],light(leather,.14),smooth=True,outline=FINE*.68)
        pt.line([at(-.11,.13,.07),at(-.09,.20,.07),at(.09,.20,.07)],shade(leather,.26),FINE*.66)
        # Fastener with a small highlight, not a floating dot in the turn.
        def disc(u,v,r,d):
            return [at(u+r*math.cos(t),v+r*math.sin(t),d) for t in (math.tau*i/16 for i in range(16))]
        pt.region([disc(.01,.09,.026,.10)],'#c4a365',outline=FINE*.46)
        if herbs:
            for u,v in [(.08,.10),(.14,.17),(.10,.22)]:
                pt.region([disc(u,v,.043,.11)],'#ae4841',outline=FINE*.6)
                pt.flat([disc(u-.009,v-.012,.013,.12)],'#e68c6b')
            pt.region([[at(.08,.07,.10),at(.20,.025,.10),at(.18,.12,.10),at(.12,.14,.10)]],
                      '#829651',outline=FINE*.55,smooth=True)
    return [Part('gnome_herb_pouches' if herbs else 'gnome_tool_pouches','torso',33.85,pt.els,
                 'Foraging pouches' if herbs else 'Tool pouches')]


def tool_pouches(ctx,zmap): return _pouches(ctx,False)
def herb_pouches(ctx,zmap): return _pouches(ctx,True)


GEAR={'gnome_mantle':mantle,'gnome_wide_belt':wide_belt,'gnome_goggles':goggles,
      'gnome_flower':flower,'gnome_tool_pouches':tool_pouches,'gnome_herb_pouches':herb_pouches}
