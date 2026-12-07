"""Reusable engineering clothing and instruments for Authority personnel."""
from __future__ import annotations
import math
from dataclasses import replace

from ...chargen.drawkit import Part, shaded_region, surface_polyline
from ...chargen.garment import outer_shell
from ...chargen.geometry import wrap180
from ...chargen.headdraw import hair_thickness
from ...chargen import hairdesign
from ...chargen.draw import grip_point
from ...chargen.svgout import FINE, shade, light
from ...chargen.wear import _webbing
from .._authority_insignia import polygons
from .. import _gate_analyzer_art as analyzer

GOLD='#d9b266'
LEATHER='#987049'
CASE='#43536a'
DARK='#263141'


def engineering_goggles(ctx,zmap):
    """Brass lens housings and an elastic strap, fitted over the actual hair.

    The lenses are two raised surfaces, not eyes painted onto the forehead.
    Keep them above the brow; the gathered puff may cover the rear strap.
    """
    fig=ctx.fig;hh=fig.hh;cut=fig.spec.hair.style
    hair=hairdesign.surface(fig,cut,hair_thickness(fig,cut),1.) if hairdesign.supported(fig,cut) else fig.skull
    shell=hair.shell(.020*hh)
    def strap_y(a):return fig.fy(.155+.13*abs(wrap180(a))/180.)
    pt=ctx.new()
    shaded_region(ctx,pt,shell,fig.fy(.105),fig.fy(.335),'#554231',
                  lambda a,y:.038*hh-abs(y-strap_y(a)),lit=True)
    angles=list(range(-180,181,4))
    surface_polyline(ctx,pt,shell,[(a,strap_y(a)-.023*hh) for a in angles], '#b38b4d',FINE*1.1)
    # A raised bridge makes the pair read as a single piece of equipment.
    bridge=shell.shell(.035*hh)
    surface_polyline(ctx,pt,bridge,[(-14.,fig.fy(.185)),(-7.,fig.fy(.151)),
                    (0.,fig.fy(.147)),(7.,fig.fy(.151)),(14.,fig.fy(.185))], '#493b30',FINE*3.4)
    surface_polyline(ctx,pt,bridge,[(-14.,fig.fy(.18)),(-7.,fig.fy(.146)),
                    (0.,fig.fy(.142)),(7.,fig.fy(.146)),(14.,fig.fy(.18))], GOLD,FINE*2.1)
    # Brass bridge and two curved lens barrels. Shape with a surface margin,
    # so a far lens disappears naturally around the head in profile.
    for sign in (-1.,1.):
        center=sign*31.;cy=fig.fy(.175)
        def rim(scale):
            return lambda a,y: 1.-((wrap180(a-center)/(28.*scale))**2+((y-cy)/(.116*hh*scale))**2)
        lens=shell.shell(.045*hh)
        shaded_region(ctx,pt,lens,cy-.125*hh,cy+.125*hh,'#514034',rim(1.06),lit=True)
        shaded_region(ctx,pt,lens.shell(.010*hh),cy-.12*hh,cy+.12*hh,GOLD,rim(.97),lit=True)
        shaded_region(ctx,pt,lens.shell(.017*hh),cy-.11*hh,cy+.11*hh,'#694b31',rim(.80),lit=True)
        glass=lens.shell(.022*hh)
        shaded_region(ctx,pt,glass,cy-.09*hh,cy+.09*hh,'#31566c',rim(.71),lit=True)
        shaded_region(ctx,pt,glass,cy-.09*hh,cy+.09*hh,'#b2d9d7',
                      lambda a,y:min(rim(.63)(a,y),(.013*hh-abs(y-(cy-.034*hh+.0007*hh*wrap180(a-center))))/hh),ink=False)
    return [Part('engineering_goggles','head',52.7,pt.els,'Raised brass diagnostic goggles')]


def engineering_harness(ctx,zmap):
    """Reuse the fitted webbing rig in leather, with a department badge."""
    parts=[replace(p,name='engineering_harness',feature=None,label='Leather tool harness')
           for p in _webbing(ctx,zmap,color=LEATHER,strap_scale=2.15,pouch_scale=1.68,
                             pouch_angles=(-38.,38.,-135.,135.),pouch_drop=1.48,
                             leather_detail=True)]
    fig=ctx.fig;T=fig.T;k=fig.k;shell=outer_shell(ctx).shell(.88*k)
    pt=ctx.new()
    for a in (0.,180.):
        if ctx.view.facing(a)<.35:continue
        y=fig.y_sh+.20*T
        shaded_region(ctx,pt,shell,y-.078*T,y+.072*T,'#29364b',
                      lambda alpha,yy:min(20.-abs(wrap180(alpha-a)),(.078*T-abs(yy-y))*3),lit=True)
        def project(x,dy):return ctx.p(shell.point(a+16*x,y+.057*T*dy,.36*k))
        pt.flat(polygons(project),GOLD)
    # Short, sturdy leather reinforcement over the upper vest seams.
    for sign in (-1.,1.):
        surface_polyline(ctx,pt,shell,[(sign*48,fig.y_sh+.055*T),(sign*57,fig.y_sh+.135*T),(sign*64,fig.y_sh+.19*T)],light(LEATHER,.23),FINE*1.7)
    parts.append(Part('engineering_badge','torso',33.5,pt.els,'Gate engineering department seal'))
    return parts



def engineering_field_pack(ctx,zmap):
    """Compact field-test housing with a tool clip, on the torso track.

    Unlike the military diagnostic backpack, this is a slim bench instrument
    with a rubber case, a removable battery and a visible calibration gauge.
    All geometry is anchored to the vest's back, not to screen coordinates.
    """
    fig=ctx.fig;k=fig.k;T=fig.T;shell=outer_shell(ctx)
    top=fig.y_sh+.10*T;bottom=fig.y_belt-.075*T
    y=(top+bottom)/2
    # A small stand-off follows the outer vest. The case does not intersect
    # the pelvis or extend below the belt where the legs articulate.
    back=min(shell.point(180.,v)[2] for v in (top,y,bottom))
    w=10.0*k; z0=back+.65*k;z1=back-5.8*k
    pt=ctx.new()
    def box(width,ya,yb,za,zb,color):
        vertices=[(-width,ya,za),(width,ya,za),(width,yb,za),(-width,yb,za),
                  (-width,ya,zb),(width,ya,zb),(width,yb,zb),(-width,yb,zb)]
        faces=[((0,1,2,3),shade(color,.25)),((4,5,6,7),color),
               ((0,1,5,4),light(color,.23)),((3,2,6,7),shade(color,.35)),
               ((0,4,7,3),shade(color,.16)),((1,5,6,2),light(color,.10))]
        for face,col in sorted(faces,key=lambda f:sum(ctx.view.depth(vertices[i]) for i in f[0])/4):
            pt.region([[ctx.p(vertices[i]) for i in face]],col,outline=FINE*.75)
    box(w,top,bottom,z0,z1,CASE)
    for a,b in ((top-.25*k,top+2.5*k),(bottom-2.5*k,bottom+.25*k)):
        box(w+.55*k,a,b,z0,z1-.55*k,DARK)
    # A rear-facing panel with physical hardware rather than a second screen.
    if ctx.view.c<-.10:
        def at(x,v):return ctx.p((x*k,top+v*(bottom-top),z1-.18*k))
        def rect(x0,y0,x1,y1,col,outline=None):
            shape=[[at(x0,y0),at(x1,y0),at(x1,y1),at(x0,y1)]]
            if outline:pt.region(shape,col,outline=outline)
            else:pt.flat(shape,col)
        rect(-7.8,.18,7.8,.64,DARK,FINE*.65)
        # Analog meter and needle, visible on the rear face only.
        dial=[at(3.8*math.cos(t),.40+.15*math.sin(t)) for t in (math.tau*i/28 for i in range(28))]
        pt.region([dial], '#b3b6a1',outline=FINE*.85)
        for i in range(5):
            t=math.pi*(1.12+.76*i/4)
            pt.line([at(2.55*math.cos(t),.40+.10*math.sin(t)),at(3.35*math.cos(t),.40+.13*math.sin(t))],DARK,FINE*.75)
        pt.line([at(0,.40),at(1.8,.31)],'#b85a43',FINE*1.2)
        rect(-6.8,.73,6.8,.86,LEATHER,FINE*.65)
        for x in (-5.,0.,5.):rect(x-.8,.76,x+.8,.81,GOLD)
        for x in (-6.,6.):
            for v in (.23,.31,.50,.58):rect(x-.45,v,x+.45,v+.035,'#708292')
    # A pair of tool handles in side clips, with brass sleeve and grip ribs.
    # Symmetric mount avoids introducing one-sided turn/mirror state.
    for sign in (-1.,1.):
        x=sign*(w+.85*k);z=z1+1.8*k
        if ctx.view.depth((x,0.,z))<ctx.view.depth((0.,0.,back)) and ctx.view.c>0:continue
        def stroke(v0,v1,color,width):
            pt.line([ctx.p((x,top+v0*(bottom-top),z)),ctx.p((x,top+v1*(bottom-top),z))],color,width*k,fixed=True,smooth=False)
        stroke(-.04,.74,DARK,3.6);stroke(-.02,.42,'#8f9ba5',1.65)
        stroke(.36,.78,LEATHER,2.6);stroke(.38,.44,GOLD,2.5)
        for v in (.52,.61,.70):stroke(v,v+.018,'#4a392d',2.5)
    return [Part('engineering_field_pack','torso',34.05 if ctx.view.c<-.10 else 24.0,
                 pt.els,'Compact engineering field-test pack')]

def gate_analyzer(ctx,zmap):
    """Optional held instrument: same drawing as the pickup, on the grip bone."""
    k=ctx.fig.k;g=ctx.p(grip_point(ctx.fig,'right'))
    # A natural diagonal carry, facing up and forward in the rest pose.
    a=math.radians(-60.);ux,uy=math.cos(a),math.sin(a);nx,ny=-uy,ux
    width=0.68+0.32*abs(ctx.view.c)
    def at(x,y):return (g[0]+k*(ux*x+nx*y*width),g[1]+k*(uy*x+ny*y*width))
    pt=ctx.new()
    def poly(points,color,outline=None):
        if outline:pt.region([[at(*p) for p in points]],color,outline=FINE*.85)
        else:pt.flat([[at(*p) for p in points]],color)
    def stroke(points,color,width):pt.line([at(*p) for p in points],color,width*k,fixed=True,smooth=False)
    analyzer.draw(poly,stroke,rear=ctx.view.c<-.25)
    return [Part('authority_gate_analyzer','near_grip',zmap['near_arm_hand']-.2,pt.els,
                 'Portable gate analyzer',opacity='near_hand_vis',opacity_default=1)]


GEAR={'authority_engineering_goggles':engineering_goggles,
      'authority_engineering_harness':engineering_harness,
      'authority_engineering_field_pack':engineering_field_pack,
      'authority_gate_analyzer':gate_analyzer}
