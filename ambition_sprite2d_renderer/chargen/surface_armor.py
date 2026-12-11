"""Articulated shell armor and staged fitting mesh on the native figure.

The shell is constructed from the same torso loft and limb profiles as the
clothing. All pieces use the ordinary rig bones, depth groups and opacity
tracks. There is no silhouette-sized screen-space prop or new runtime effect.
"""
from dataclasses import dataclass, replace
import math
import json
from pathlib import Path
import xml.etree.ElementTree as ET

from . import wear
from .draw import draw_hand
from .drawkit import Part, SIDES, make_ctx, surface_polyline
from .geometry import hull, lerp, loft_region, wrap180
from .limbs import arm_profile, calf_profile, thigh_profile
from .svgout import FINE, style
from ..authoring.rigdoc import sample_channel_spec


@dataclass(frozen=True)
class ArmorStyle:
    base: str = '#323a52'
    dark: str = '#1e2438'
    edge: str = '#7082a6'
    plate: str = '#485572'
    seam: str = '#287f8c'
    light: str = '#82ecde'
    flash: str = '#d6fcf6'


ARMOR_PREFIX = 'armor__'
CLEARANCES = (8., 5., 2.7, 1.1, .3)


def _limb_profiles(fig, side):
    profiles=(arm_profile(fig,side,True),arm_profile(fig,side,False),
              thigh_profile(fig,side),calf_profile(fig,side))
    if any(p is None for p in profiles):
        raise ValueError('surface armor requires modeled human limbs')
    return tuple((name,p.shell(a*fig.k,b*fig.k)) for name,p,a,b in zip(
        ('arm_u','arm_l','leg_u','leg_l'),profiles,(.9,.9,.85,.95),(.9,.7,.95,1.15)))


def _plate(ctx, pt, profile, start, end, colors):
    """Chamfered rigid plate, stopping short of the articulated hinge."""
    outline = profile.outline(ctx.view, start, end, round_a=False, round_b=False)
    left, right = outline.negative, outline.positive
    # The small chamfers follow the rails, not a bounding rectangle.
    def section(i, frac):
        return tuple(lerp(a, b, frac) for a,b in zip(left[i],right[i]))
    corners = [section(0,.19), section(0,.81), *right[2:-2],
               section(-1,.81), section(-1,.19), *left[-3:1:-1]]
    pt.region([corners], colors.plate, outline=.68*FINE)
    pt.flat([[section(0,.19),section(0,.81),right[2],section(2,.24)]], colors.edge)
    pt.flat([[*left[2:-2], *[section(i,.19) for i in range(len(left)-3,1,-1)]]], colors.base)
    pt.line([section(i,.56) for i in range(3,len(left)-3)], colors.seam, 1.1*FINE)
    pt.line([section(i,.56) for i in range(4,len(left)-4)], colors.light, .48*FINE)
    pt.dot(section(len(left)-4,.56), .85*ctx.fig.k, colors.light)


def _torso_plates(ctx, pt, shell, colors):
    fig=ctx.fig
    a,b=fig.y_sh-.8*fig.k,fig.y_under+.035*fig.T
    # Broad pectoral plate tapering toward the sternum, with a separate
    # articulated abdomen. Draw its front and back in object space.
    for center in (0.,180.):
        def chest(alpha,y):
            t=(y-a)/(b-a)
            half=lerp(66.,52.,max(0.,min(1.,t))) - 20.*max(0.,1.-min(t,1.-t)/.14)
            return min(y-a,b-y,(half-abs(wrap180(alpha-center)))*.18)
        pt.region(loft_region(ctx.view,shell,a,b,chest), colors.plate, outline=.72*FINE)
        surface_polyline(ctx,pt,shell,[(center-43,a+.10*(b-a)),(center,a+.065*(b-a)),
                         (center+43,a+.10*(b-a))],colors.edge,.85*FINE)
        y0=fig.y_under+.10*fig.T
        for i in range(3):
            lo=y0+i*.12*fig.T;hi=lo+.09*fig.T
            if hi>fig.y_belt:break
            def abdominal(alpha,y):
                t=(y-lo)/(hi-lo)
                half=49.-16.*max(0.,1.-min(t,1.-t)/.23)
                return min(y-lo,hi-y,(half-abs(wrap180(alpha-center)))*.18)
            pt.region(loft_region(ctx.view,shell,lo,hi,abdominal),colors.base,outline=.55*FINE)
        y=fig.y_chest+.015*fig.T
        for side in (-1.,1.):
            route=[(center,y),(center+side*29,y),(center+side*44,y-.12*fig.T),
                   (center+side*54,y-.12*fig.T)]
            surface_polyline(ctx,pt,shell,route,colors.seam,1.45*FINE)
            surface_polyline(ctx,pt,shell,route,colors.light,.55*FINE)
        if ctx.view.facing(center)>.15:
            # A faceted core on the projected chest, not a camera-facing dot.
            r=.065*fig.T
            shape=[(center,y-r),(center+15,y),(center,y+r),(center-15,y)]
            pts=[ctx.p(shell.point(alpha,h,.35)) for alpha,h in shape]
            pt.region([pts], colors.dark, outline=.72*FINE)
            pt.flat([[ctx.p(shell.point(center+(alpha-center)*.57,y+(h-y)*.57,.4))
                      for alpha,h in shape]],colors.light)
    y=fig.y_belt-.015*fig.T
    pt.region(loft_region(ctx.view,shell,y-.022*fig.T,y+.035*fig.T),colors.dark,outline=.65*FINE)
    surface_polyline(ctx,pt,shell,[(a,y) for a in range(-180,181,15)],colors.edge,.65*FINE)


def armor_parts(ctx,zmap,*,colors=ArmorStyle()):
    """Alternate wardrobe on the *same* resolved body and bones.

    Use the garment constructors for the continuous undersuit; plates are
    drawn on its surface. The bare head is never copied or recolored.
    """
    fig=ctx.fig; o=fig.spec.outfit
    if o.top not in ('sweater','shirt') or o.sleeves!='long' or o.bottom!='trousers' or o.shoes!='shoes' or o.outer!='none':
        raise ValueError('surface armor currently requires a long-sleeved top, trousers and shoes')
    alternate=replace(fig,spec=replace(fig.spec,outfit=replace(o,top_color=colors.base,
        bottom_color=colors.dark,shoe_color=colors.base,shirt_collar_color='',neckline='crew')))
    ac=make_ctx(alternate,ctx.view,ctx.cv)
    originals=wear.top_parts(ac,zmap)+wear.legwear_parts(ac,zmap)+wear.footwear_parts(ac,zmap)
    by_name={p.name:p for p in originals}
    pt=ac.new();shell=wear.fitted_top(ac)[1].shell(.36*fig.k)
    _torso_plates(ac,pt,shell,colors)
    by_name['torso__top'].els.extend(pt.els)
    for depth,side,_ in SIDES:
        for seg,profile in _limb_profiles(fig,side):
            pt=ac.new()
            profile=profile.shell(.85*fig.k,.85*fig.k)
            if seg=='arm_u':
                _plate(ac,pt,profile,.035,.46,colors)
                _plate(ac,pt,profile,.51,.91,colors)
            else:
                _plate(ac,pt,profile,.09,.91,colors)
            suffix='top' if seg.startswith('arm') else 'legwear'
            by_name[f'{depth}_{seg}__{suffix}'].els.extend(pt.els)
        # A segmented sabaton follows the actual shoe's instep.
        pt=ac.new();sole,top,collar=wear.foot_points(fig,side)
        toe=hull(ctx.p(q) for q in top[4:])
        cx=sum(x for x,y in toe)/len(toe);cy=sum(y for x,y in toe)/len(toe)
        inset=[(lerp(cx,x,.85),lerp(cy,y,.85)) for x,y in toe]
        pt.region([inset],colors.plate,outline=.55*FINE)
        for j in (4,6,8):
            pt.line([ctx.p(top[j]),ctx.p(top[j+1])],colors.edge,.48*FINE)
        by_name[f'{depth}_foot__footwear'].els.extend(pt.els)
    # Redraw all four hand shapes in the gauntlet palette.
    parts=[replace(p,name=ARMOR_PREFIX+p.name, label='Armor - '+p.label,
                   backing_for=ARMOR_PREFIX+p.backing_for if p.backing_for else None,
                   opacity='armor_vis',opacity_default=0,feature=None) for p in originals]
    glove=replace(ctx,skin=colors.plate,skin_sh=colors.base,skin_dk=colors.dark)
    for depth,side,_ in SIDES:
        for shape in ('','open','relaxed','point'):
            name=f'{depth}_hand'+('_'+shape if shape else '')
            parts.append(Part(ARMOR_PREFIX+name,f'{depth}_grip',zmap[f'{depth}_arm_hand'],
                draw_hand(glove,side,shape),'Armor - '+name,'armor_'+name+'_vis',0))
    return parts


def _mesh_loft(ctx,pt,shell,y0,y1,colors,*,bands=5):
    if y1<=y0:return
    polys=loft_region(ctx.view,shell,y0,y1)
    pt.flat(polys,colors.light,opacity=.12)
    for poly in polys:pt.line([*poly,poly[0]],colors.seam,.95*FINE,smooth=False)
    for i in range(bands+1):
        y=lerp(y0,y1,i/bands)
        surface_polyline(ctx,pt,shell,[(a,y) for a in range(-180,181,15)],colors.light,.55*FINE)
    for a in range(-180,180,30):
        surface_polyline(ctx,pt,shell,[(a,y0),(a+20,y1)],colors.light,.48*FINE)
        surface_polyline(ctx,pt,shell,[(a+20,y0),(a,y1)],colors.seam,.48*FINE)


def _mesh_limb(ctx,pt,profile,colors):
    o=profile.outline(ctx.view);a,b=o.negative,o.positive
    pt.flat([o.polygon],colors.light,opacity=.13)
    pt.line([*o.polygon,o.polygon[0]],colors.seam,.90*FINE,smooth=False)
    def q(i,f):return tuple(lerp(x,y,f) for x,y in zip(a[i],b[i]))
    ids=list(range(0,len(a),4))
    if ids[-1]!=len(a)-1:ids.append(len(a)-1)
    for i in ids:pt.line([a[i],b[i]],colors.light,.60*FINE)
    for f in (.33,.67):pt.line([q(i,f) for i in range(len(a))],colors.light,.48*FINE)
    for i,j in zip(ids,ids[1:]):
        pt.line([a[i],q(j,.33)],colors.seam,.52*FINE)
        pt.line([q(i,.33),q(j,.67)],colors.seam,.52*FINE)
        pt.line([q(i,.67),b[j]],colors.seam,.52*FINE)


def _mesh_hand(ctx,side,clearance,colors):
    # The existing HandGen silhouette includes actual fingers and palm.
    # Only the boundary pass is used; no second hand anatomy is invented.
    ink=style().ink;out=[]
    for el in draw_hand(ctx,side,'open'):
        if el.fill!=ink and el.stroke!=ink:continue
        out.append(replace(el,fill=colors.light if el.fill==ink else 'none',
                           stroke=colors.seam,width=max(el.width,ctx.cv.w(.35))+
                           ctx.cv.w(min(2.5,clearance)*.55),opacity=.20))
    return out


def _mesh_foot(ctx,pt,side,clearance,colors):
    sole,top,collar=wear.foot_points(ctx.fig,side)
    points=hull(ctx.p(p) for p in sole+top+collar)
    cx=sum(x for x,y in points)/len(points);cy=sum(y for x,y in points)/len(points)
    floor=max(y for x,y in points)
    def expand(q):
        x,y=q;dx,dy=x-cx,y-cy;length=max(1e-6,math.hypot(dx,dy))
        return x+clearance*.48*dx/length,min(floor,y+clearance*.48*dy/length)
    poly=[expand(q) for q in points]
    pt.flat([poly],colors.light,opacity=.12)
    pt.line([*poly,poly[0]],colors.seam,.72*FINE,smooth=False)
    for i in (2,4,6,8):
        pt.line([expand(ctx.p(top[i])),expand(ctx.p(top[i+1]))],colors.light,.5*FINE)


def manifold_parts(ctx,zmap,*,colors=ArmorStyle()):
    """Five progressively tighter articulated mesh fits.

    Clearances are radial distances in the resolved figure's body units.
    Stages are ordinary editable rig alternatives, not a fixed outline.
    Each follows the same solved torso and limbs at every intermediate pose.
    """
    fig=ctx.fig;out=[]
    stages=[(str(i),c,colors) for i,c in enumerate(CLEARANCES)]
    stages.append(('lock',.8,replace(colors,light=colors.flash,seam=colors.light)))
    for stage,clearance,ink in stages:
        vis=f'ability_manifold_{stage}_vis'
        def part(name,bone,z,pt):
            out.append(Part(f'manifold_{stage}_{name}',bone,z,pt.els,
                            f'Manifold fit {stage} - {name}',vis,0))
        shell=wear.fitted_top(ctx)[1].shell(clearance*fig.k)
        pt=ctx.new();_mesh_loft(ctx,pt,shell,shell.top,fig.y_belt,ink)
        part('torso','torso',zmap['torso']+2.5,pt)
        pt=ctx.new();_mesh_loft(ctx,pt,fig.torso.shell((1.+clearance)*fig.k),fig.y_belt,fig.y_crotch,ink,bands=2)
        part('pelvis','pelvis',zmap['pelvis']+2.5,pt)
        for depth,side,_ in SIDES:
            for seg,profile in _limb_profiles(fig,side):
                pt=ctx.new();_mesh_limb(ctx,pt,profile.shell(clearance*fig.k,clearance*fig.k),ink)
                bone=f'{depth}_{seg}';part(bone,bone,zmap[bone]+2.5,pt)
            out.append(Part(f'manifold_{stage}__{depth}_hand_open',f'{depth}_grip',
                            zmap[f'{depth}_arm_hand']+2.5,_mesh_hand(ctx,side,clearance,ink),
                            f'Manifold fit {stage} - {depth} hand',vis,0))
            pt=ctx.new();_mesh_foot(ctx,pt,side,clearance*fig.k,ink)
            bone=f'{depth}_leg_foot';part(bone,bone,zmap[bone]+2.5,pt)
    return out


def _binary_track(keys):
    """Remove redundant holds without changing their exact switch phases."""
    out=[]
    for t,v in keys:
        if not out or out[-1][1]!=v:out.append([t,float(v),'hold'])
    return {'const':out[0][1]} if len(out)==1 else {'keys':out}


@dataclass(frozen=True)
class ArmorSwitch:
    """One atomic wardrobe change on the authored, normalized clip clock."""
    phase: float
    from_armored: bool

    def __post_init__(self):
        if not math.isfinite(self.phase) or not 0. < self.phase < 1.:
            raise ValueError('wardrobe switch phase must be strictly inside the clip')
        if not isinstance(self.from_armored, bool):
            raise TypeError('wardrobe switch source must be a boolean')

    def reversed(self):
        return ArmorSwitch(round(1. - self.phase, 12), not self.from_armored)

    def track(self):
        return {'keys': [[0., float(self.from_armored), 'hold'],
                         [self.phase, float(not self.from_armored), 'hold']]}


def bind_armor_switches(doc, clips, *, transitions, armored=False):
    """Compile a wardrobe switch into ordinary, mutually exclusive channels.

    Run *after* the pose compiler, which must still see the original hand
    shape channels. Their gated copies switch on the same clock as clothing,
    even when different views oversample the physical motion differently.
    """
    for name in clips.keys() & transitions.keys():
        if clips[name]['loop']:
            raise ValueError(f'wardrobe transition {name} cannot loop')
    hand_defaults={}
    for p in doc['parts']:
        name=p['name']
        if name.startswith(ARMOR_PREFIX):continue
        if name.startswith(('near_hand','far_hand')) and p.get('opacity_channel')==name+'_vis':
            source=p['opacity_channel'];default=float(p.get('opacity_default',0.))
            hand_defaults[source]=default
            p['opacity_channel']='plain_'+source
        elif (p.get('feature') or '').startswith(('top:','legwear:','footwear:')):
            if p.get('opacity_channel'):raise ValueError('armor wardrobe has an independent opacity channel')
            p['opacity_channel']='plain_armor_vis';p['opacity_default']=1.
    for p in doc['parts']:
        channel=p.get('opacity_channel') or ''
        if channel=='armor_vis':p['opacity_default']=float(armored)
        elif channel=='plain_armor_vis':p['opacity_default']=float(not armored)
        elif channel.startswith('plain_') and channel[6:] in hand_defaults:
            p['opacity_default']=hand_defaults[channel[6:]]*float(not armored)
        elif channel.startswith('armor_') and channel[6:] in hand_defaults:
            p['opacity_default']=hand_defaults[channel[6:]]*float(armored)
    for name,clip in clips.items():
        channels=clip['channels']; loop=clip['loop']
        mode=transitions[name].track() if name in transitions else {'const':float(armored)}
        times={0.,*(k[0] for k in mode.get('keys',()))}
        channels['armor_vis']=mode
        channels['plain_armor_vis']=_binary_track((t,1.-sample_channel_spec(mode,t,loop)) for t in sorted(times))
        for source,default in hand_defaults.items():
            track=channels.get(source,{'const':default})
            if 'expr' in track or any(k[2]!='hold' for k in track.get('keys',())):
                raise ValueError('armor hand gates require discrete hand shape tracks')
            phases=sorted(times|{k[0] for k in track.get('keys',())})
            for prefix,invert in (('plain_',True),('armor_',False)):
                channels[prefix+source]=_binary_track((t,sample_channel_spec(track,t,loop)*
                    ((1.-sample_channel_spec(mode,t,loop)) if invert else sample_channel_spec(mode,t,loop))) for t in phases)
    return clips


def sync_editor_defaults(svg_path,rig_paths):
    """Keep the editable SVG's wardrobe switches identical to the rig rest.

    The solver must see the ungated hand names while compiling. The wardrobe
    bindings are finalized afterward, so mirror only those changes into the
    editor SVG (no geometry is edited or reprojected here).
    """
    svg_path=Path(svg_path);tree=ET.parse(svg_path)
    ET.register_namespace('','http://www.w3.org/2000/svg')
    ET.register_namespace('inkscape','http://www.inkscape.org/namespaces/inkscape')
    nodes={n.get('id'):n for n in tree.iter() if n.get('id')}
    for view,path in rig_paths.items():
        doc=json.loads(Path(path).read_text())
        for p in doc['parts']:
            channel=p.get('opacity_channel') or ''
            if not channel.startswith(('plain_','armor_')):continue
            node=nodes[view+'-'+p['name']];default=float(p['opacity_default'])
            node.set('data-rig-opacity',channel)
            node.set('data-rig-opacity-default',str(default))
            if default==0.:
                node.set('data-rig-editor-visibility','editor-only');node.set('style','display:none')
            else:
                node.attrib.pop('data-rig-editor-visibility',None);node.attrib.pop('style',None)
    tree.write(svg_path,encoding='utf-8',xml_declaration=True)
