"""Woodland faerie: a flying person, not an intrinsically hostile creature.

Reusable wing, limb and garment rasters use the local part scene already used
by winged fantasy actors. Yaw poses have separately authored anatomy. The
presentation charge is cosmetic; the action set owns damage and shot birth.
"""
from __future__ import annotations

from dataclasses import dataclass
from copy import deepcopy
import math
from pathlib import Path

from ...authoring.common_draw import draw_star as star
from ...authoring.rig import (
    add, sub, lerp_tuple as mix, rotate_point as rot, frame_phase as phase, smooth_track as track, vec as polar,
)
from ...core.curves import bezier_segments
from ...core.slash_envelope import convex_hull
from ._imp_parts import ImpScene, chain, quant, turn_frame
from ._faerie_style import (
    FaerieStyle, NEUTRAL, PETAL, TRAIL, PRESETS, DEFAULT_STYLE,
    blend_styles, style_for, lerp_color as _lerp_color,
)
from ...authoring.sheet_build import build_sheet
from ...authoring.part_flipbook import publish_rig_flipbook, recorded_paint
from ...core.measure import body_metrics_for_box

TARGET_NAME = 'faerie'
FRAME_SIZE = (264, 244)
ORIGIN = (132., 136.)
# Wings, raised hands and hair ornaments are not collision geometry.
BODY_BOX = (109, 77, 155, 198)
ROWS = [('idle', 16, 65), ('walk', 12, 65), ('run', 12, 45), ('fly', 16, 50),
        ('turnaround', 5, 44), ('notice', 8, 45), ('aim', 12, 40),
        ('brain_windup', 12, 40), ('shoot', 10, 38),
        ('attack_side', 12, 80), ('air_forward', 12, 80),
        ('hit', 8, 50), ('death', 18, 55)]
LOOPS = {'idle', 'walk', 'run', 'fly'}
TRAITS = ['fantasy', 'fey', 'faerie', 'winged', 'npc']
ACTOR_METADATA = {
    'actor': {'character_id': TARGET_NAME, 'display_name': 'Faerie'},
    'body': {'body_plan': 'Biped', 'body_kind': 'Floating',
             'mass_class': 'Light', 'locomotion_hint': 'Fly', 'traits': TRAITS},
    'capabilities': {'traversal': {'walk': True, 'fly': True}},
    'actions': {'default_preset': 'faerie_magic'},
    'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
    'tags': TRAITS,
    'authoring_description': 'A woodland faerie with configurable appearance, pointed ears, leaf-woven clothing and four veined wings.',
    'gameplay_description': 'A flying fey who gathers a mote between their palms and flicks it toward a target. A close-range palm strike is available for defense. Hostility belongs to placement and provocation, not species.',
    'animation_bindings': {
        'default': {'animation': 'idle', 'events': []},
        'locomotion.walk': {'animation': 'walk', 'events': []},
        'locomotion.run': {'animation': 'run', 'events': []},
        'locomotion.fly': {'animation': 'fly', 'events': []},
        'locomotion.turnaround': {'animation': 'turnaround', 'events': []},
        'action.ranged.primary': {'animation': 'shoot', 'events': [
            {'t': .18/.38, 'event': 'projectile_release', 'source': 'faerie.mote'}]},
        'action.melee.primary': {'animation': 'attack_side', 'events': [
            {'t': .48/.96, 'event': 'hitbox_active_start', 'source': 'faerie.palm'},
            {'t': .60/.96, 'event': 'hitbox_active_end', 'source': 'faerie.palm'}]},
        'combat.hurt': {'animation': 'hit', 'events': []},
        'combat.death': {'animation': 'death', 'events': []},
    },
}

INK = '#382c37'



def actor_metadata(style):
    result = deepcopy(ACTOR_METADATA)
    result['actor']['character_id'] = style.target
    result['actor']['display_name'] = {
        'faerie': 'Faerie',
        'faerie_trail': 'Trail Faerie',
        'faerie_neutral': 'Neutral Faerie',
    }.get(style.target, style.target.replace('_', ' ').title())
    result['authoring_description'] = ('A woodland faerie with pointed ears, swept hair, '
                                      'leaf-woven clothing and four veined wings.')
    return result


@dataclass(frozen=True)
class Pose:
    p: float = 0.
    bob: float = 0.
    pitch: float = 0.
    travel: float = 0.
    alert: float = 0.
    charge: float = 0.
    release: float = 0.
    strike: float = 0.
    hurt: float = 0.
    death: float = 0.
    recoil: float = 0.
    palm_load: float = 0.


def _pose(anim, i, n):
    t = phase(i, n, anim in LOOPS)
    p = math.tau*t
    if anim == 'idle':
        return Pose(p, 2.3*math.sin(p), 2*math.sin(p))
    if anim in ('walk', 'run', 'fly'):
        v = {'walk': .28, 'run': .95, 'fly': .72}[anim]
        return Pose(p, (2+v)*math.sin(p), 17*v+3*math.sin(p), travel=v)
    if anim == 'notice':
        a = track(t, [(0,0),(.3,1),(1,.65)])
        return Pose(p, -4*a, -7*a, alert=a)
    if anim in ('aim', 'brain_windup'):
        a = track(t, [(0,0),(.32,.35),(.76,1),(1,1)])
        return Pose(p, -2*a, -8*a, charge=a)
    if anim == 'shoot':
        charge = track(t, [(0,1),(.22,.96),(.43,0),(1,0)])
        release = track(t, [(0,0),(.27,0),(.44,1),(.57,1),(1,0)])
        recoil = track(t, [(0,0),(.48,0),(.72,1),(1,0)])
        return Pose(p, -2*charge-2*release+3*recoil, -8*charge+5*release-14*recoil,
                    charge=charge, release=release, recoil=recoil)
    if anim in ('attack_side', 'air_forward'):
        load = track(t, [(0,0),(.30,1),(.37,1),(.45,0),(1,0)])
        s = track(t, [(0,0),(.37,0),(.45,1),(.66,1),(.83,0),(1,0)])
        r = track(t, [(0,0),(.65,0),(.8,.72),(1,0)])
        return Pose(p, 2*s, -8*load+11*s-8*r, strike=s, recoil=r, palm_load=load)
    if anim == 'hit':
        h = track(t, [(0,.72),(.22,1),(.65,.32),(1,0)])
        return Pose(p, 4*h, -23*h, hurt=h)
    if anim == 'death':
        d = track(t, [(0,0),(.18,.25),(.65,1),(1,1)])
        return Pose(p, 19*d, -51*d, hurt=.7*(1-d), death=d)
    raise ValueError(anim)


def _path(start, *segments):
    return bezier_segments(start, segments)


def _shape(c, start, *segments, fill, edge=INK, width=1.7):
    c.poly(_path(start,*segments),fill,edge,width)


def _wing(c, name, root, tip, lower, q, *, direction=1):
    """Each wing is a leaf-shaped membrane with a root-to-tip rib network.

    The endpoints are authored for the projection. Flapping changes the local
    wing rotation, and a small shape bank handles folds, without a yaw warp.
    """
    style = c.style
    dx,dy = (v * style.wing_span for v in tip)
    bend = quant(.26*q.charge+.17*q.recoil+.5*q.death+.18*q.hurt+.24*q.palm_load, .125)
    # Small per-wing flutter in local pitch, rather than whole-sprite scaling.
    beat = math.sin(2*q.p + (0.7 if lower else 0.))
    amp = (12 if lower else 18)*(1-.75*q.charge-.7*q.death-.8*q.palm_load)
    tilt = direction*(amp*beat + (8 if lower else -8)*q.alert + 18*q.death)
    tilt += math.copysign(18 if lower else 39, -dx) * q.palm_load
    with c.part(name,root,key=(tip,lower,bend),degrees=tilt):
        a = root
        b = add(root, (dx*(1-.24*bend),dy*(1-.12*bend)))
        d = sub(b,a); l = math.hypot(*d)
        normal = (-d[1]/l,d[0]/l)
        width = (19 if lower else 25)*(1-.56*bend)*style.wing_roundness
        vein = style.vein_emphasis
        roundness = style.wing_roundness - 1.
        def W(u,v):
            return add(mix(a,b,u),(normal[0]*v*width,normal[1]*v*width))
        # Rounded distal lobe, tapered root. Both sides use the same palette.
        _shape(c,a,(W(.28,-.76),W(.69,-1.08),W(.88,-.55)),
               (W(1.04-.07*roundness,-.34-.18*roundness),W(1.06-.09*roundness,.12+.20*roundness),W(.93,.46+.10*roundness)),
               (W(.76,1.0),W(.43,.79),a),fill=style.wing,edge=style.wing_edge,width=1.45)
        # Interior regions and curving veins keep the insect-wing structure
        # visible even in narrow intermediate views.
        _shape(c,W(.09,0),(W(.34,-.50),W(.74,-.70),W(.96,-.05)),
               (W(.64,-.22),W(.30,-.02),W(.09,0)),fill=style.wing_light,edge=None)
        _shape(c,W(.14,.03),(W(.45,.18),W(.75,.24),W(.92,.07)),
               (W(.66,.66),W(.40,.76),W(.14,.03)),fill=style.wing_panel,edge=None)
        c.line(_path(a,(W(.35,-.09),W(.66,.10),b)),style.wing_edge,1.35*vein)
        for u,v in ((.28,.7),(.47,.83),(.66,.64),(.80,.44)):
            for side in (-1,1):
                end = W(u+.10,side*v)
                c.line(_path(W(u-.13,0),(W(u,side*.06),W(u+.04,side*v*.55),end)),style.wing_edge,.75*vein)
        c.line(_path(W(.24,-.43),(W(.42,-.67),W(.70,-.65),W(.86,-.27))),style.wing_light,1.15)
        # A narrow double vein and a handful of small light cells, not a
        # flat leaf midrib. The markings follow the same projected geometry.
        for u,v in ((.57,-.35),(.68,-.34),(.79,-.24),(.71,.28)):
            c.oval(W(u,v),1.5,.85,style.wing_light,None,.7,angle=18)
        c.line(_path(W(.49,.54),(W(.68,.7),W(.87,.43),W(.94,.1))),style.wing_edge,.65*vein)


def _wings(c, view, q):
    # Wing directions are not shared by the projections: the distal landmarks
    # trace distinct silhouettes, including the rear pair visible from front.
    roots = {
        'side':    ((4,-19),(-10,-17),(-43,-67),(-54,9),(-81,-48),(-70,39)),
        'quarter':((8,-19),(-10,-17),(48,-65),(40,35),(-79,-58),(-64,42)),
        'front':   ((11,-17),(-11,-17),(80,-61),(70,36),(-80,-61),(-70,36)),
    }
    far,near,fu,fl,nu,nl=roots[view]
    prefix = '' if view=='side' else view+'_'
    _wing(c,prefix+'far_lower_wing',far,fl,True,q,direction=-1)
    _wing(c,prefix+'far_upper_wing',far,fu,False,q,direction=-1)
    _wing(c,prefix+'near_lower_wing',near,nl,True,q)
    _wing(c,prefix+'near_upper_wing',near,nu,False,q)


def _braids(c, view, q):
    """Articulated side locks grow continuously into long woven braids.

    Short hair retains the same attachment and topology. Both sides share
    the same hair palette, with far-side visibility determined by overlap.
    """
    style=c.style
    length=style.hair_length
    prefix='' if view=='side' else view+'_'
    head_tilt=-5*q.alert+3*q.charge+8*q.release-13*q.hurt-16*q.death
    specs={'side':[('near',(-16,-35),-1,1.)],
           'quarter':[('far',(14,-35),1,.82),('near',(-16,-35),-1,1.)],
           'front':[('far',(15,-35),1,1.),('near',(-15,-35),-1,1.)]}[view]
    for side,anchor,sign,depth in specs:
        dest=add((0,-35),rot(sub(anchor,(0,-35)),head_tilt))
        sway=(sign*(4*math.sin(q.p)+8*q.recoil+14*q.death)+17*q.travel)*length
        with c.part(prefix+side+'_braid',anchor,key=view,degrees=head_tilt+sway,at=dest):
            # A flowing continuous outer lock under the overlapping weave.
            # The short endpoint ends at the nape; no braid snaps on/off.
            def H(x,y):
                return (anchor[0]+sign*x*(.55+.45*length)*depth*style.hair_volume,
                        anchor[1]+y*(.16+.84*length)*depth)
            _shape(c,H(-3,-2),(H(6,-3),H(9,11),H(7,22)),
                   (H(8,27),H(5,33),H(3,36)),
                   (H(-2,33),H(-4,15),H(-3,-2)),fill=style.hair,width=.9)
            for k in range(5):
                x,y=H(2+k*.7,3+k*5.4)
                rx=(5.1-k*.52)*(.55+.45*length)*depth*style.hair_volume
                ry=(4.6-k*.35)*(.16+.84*length)*depth
                # At the short endpoint this reads as a few subtle locks.
                c.oval((x,y),rx,ry,style.hair,INK,.55+.4*length,angle=sign*(-1)**k*22*length)
                c.line([H(k*.7,1+k*5.4),H(2+k*.7,k*5.4),H(4+k*.7,2+k*5.4)],style.hair_light,.6+.25*length)
            c.line([H(2,28),H(6,28)],style.hair_light,.65+.7*length)


def _head(c, view, q):
    """Separate crown, rear hair, head and expression, using authored views."""
    style=c.style
    prefix='' if view=='side' else view+'_'
    anchor=(0,-35)
    tilt=-5*q.alert+3*q.charge+8*q.release-13*q.hurt-16*q.death
    # All crowns use the same head pivot; the side locks are articulated
    # separately behind the limbs and head.
    with c.part(prefix+'hair_back',anchor,key=view,degrees=tilt):
        _shape(c,(-16,-47),((-23*style.hair_volume,-62-5*(style.hair_volume-1)),(-8,-67-8*(style.hair_volume-1)),(5,-63)),
               ((20*style.hair_volume,-63),(22*style.hair_volume,-49),(17,-36)),((16,-26),(4,-23),(-5,-25)),
               ((-18*style.hair_volume,-23),(-22*style.hair_volume,-33),(-16,-47)),fill=style.hair_dark,width=1.5)
        c.oval((-15,-35+2*style.hair_length),(6+2*style.hair_length)*style.hair_volume,
               6+4*style.hair_length,style.hair,INK,1.15,angle=22)
    with c.part(prefix+'head',anchor,key=view,degrees=tilt):
        # Ear silhouettes sit beneath the cheek and crown; no rectangular eyes.
        ears={'side':[(-12,-38,-31,-46,-12,-28)],
              'quarter':[(-13,-39,-32,-48,-12,-28),(15,-41,27,-48,15,-32)],
              'front':[(-15,-39,-30,-48,-13,-28),(15,-39,30,-48,13,-28)]}[view]
        for x,y,tx,ty,bx,by in ears:
            tx,ty = mix((x,y),(tx,ty),style.ear_length)
            _shape(c,(x,y-3),((mix((x,y),(tx,ty),.6)),(tx,ty),(tx,ty)),
                   ((tx*.84,ty+9),(bx-1,by),(bx,by)),((x+3,by),(x+3,y),(x,y-3)),fill=style.skin,width=1.3)
            c.line([(tx*.91,ty+4),(x,y),(bx,by-3)],style.skin_shade,1.15)
        jaw=style.jaw
        if view=='side':
            _shape(c,(-13,-52),((-2,-59),(13,-54),(14,-44)),
                   ((13,-40),(20,-37),(21,-34)),((20,-32),(16,-32),(15,-31)),
                   ((17,-28),(14+jaw,-23),(7+.45*jaw,-20)),((-1,-17-.22*jaw),(-14-.3*jaw,-24),(-15,-37)),
                   ((-16,-44),(-16,-48),(-13,-52)),fill=style.skin,width=1.55)
            _shape(c,(-9,-44),((-2,-48),(10,-43),(10,-39)),
                   ((6,-34),(12,-28),(7,-24)),((-3,-24),(-10,-32),(-9,-44)),fill=style.skin_light,edge=None)
        elif view=='quarter':
            _shape(c,(-15,-49),((-7,-60),(13,-55),(18,-46)),
                   ((18,-40),(18,-36),(23,-33)),((22,-30),(18,-30),(16,-30)),
                   ((16+jaw,-25),(10+.5*jaw,-20),(4+.25*jaw,-19)),((-7,-19),(-17-.4*jaw,-27),(-18,-39)),
                   ((-18,-44),(-17,-47),(-15,-49)),fill=style.skin,width=1.55)
            _shape(c,(-11,-43),((-4,-48),(7,-45),(9,-40)),
                   ((11,-35),(11,-26),(3,-24)),((-6,-24),(-12,-32),(-11,-43)),fill=style.skin_light,edge=None)
        else:
            _shape(c,(-15,-49),((-8,-60),(8,-60),(15,-49)),
                   ((18,-41),(18+jaw,-31),(12+jaw,-25)),((9+.5*jaw,-21),(4+.25*jaw,-19),(0,-19)),
                   ((-4-.25*jaw,-19),(-9-.5*jaw,-21),(-12-jaw,-25)),((-18-jaw,-31),(-18,-41),(-15,-49)),fill=style.skin,width=1.55)
            _shape(c,(-11,-42),((-5,-47),(7,-46),(11,-42)),
                   ((11,-33),(7,-25),(0,-23)),((-7,-25),(-11,-32),(-11,-42)),fill=style.skin_light,edge=None)
    with c.part(prefix+'hair_crown',anchor,key=view,degrees=tilt):
        # Shared swept crown with matched control points in every preset.
        # Hair_sweep changes the shape of the crest and the diagonal part.
        h=style.hair_sweep; l=style.hair_length; v=style.hair_volume-1.
        end=(16+h,-46+h) if view!='front' else (15+h,-45+2*h)
        _shape(c,(-18,-43),((-21-2*h-8*v,-53),(-16-6*v,-62-2*h-8*v),(-8+5*h,-63-2*h-8*v)),
               ((-3,-66-8*v),(2,-67-h-8*v),(5,-69+2*h-9*v)),((8,-66-2*h-8*v),(9,-64-h-7*v),(11,-64+h-7*v)),
               ((21+2*h+7*v,-62-5*v),(23+1.5*h+7*v,-52),end),((12-2*h,-53+4*h),(7,-54),(3+h,-56)),
               ((-2-h,-48),(-10,-47+4*h),(-14-3*h,-39+3*h)),
               ((-17,-38),(-19,-40),(-18,-43)),fill=style.hair,width=1.55)
        _shape(c,(-15-2*h,-49),((-14-h-5*v,-58-3*h-6*v),(-7,-60-3*h-6*v),(1+3*h,-62+2*h-6*v)),
               ((-2-2*h,-55-h),(-7-3*h,-51+3*h),(-12-3*h,-48+3*h)),
               ((-14-h,-47+2*h),(-15-h,-48),(-15-2*h,-49)),fill=style.hair_light,edge=None)
        c.line(_path((1,-64+h-7*v),((9,-65-7*v),(16+5*v,-59-3*v),(18,-51))),style.hair_light,1.1)
        # Tapered side locks stay attached to the crown, and become longer
        # with the braid parameter. The far lock is visible only in front.
        _shape(c,(-17,-43),((-20,-40),(-17-2*l,-36+3*l),(-18-5*l,-36+9*l)),
               ((-15,-36+9*l),(-12,-37+4*l),(-12,-43)),
               ((-13,-44),(-15,-43),(-17,-43)),fill=style.hair,width=1.1)
        if view=='front':
            _shape(c,(13,-50),((20+2*l,-43),(16+l,-36),(17+3*l,-36+7*l)),
                   ((13,-37+5*l),(12,-39),(10,-47)),((11,-49),(12,-50),(13,-50)),fill=style.hair,width=1.05)
        # A leaf clasp is common to all three outfits, not a gender marker.
        x=-9 if view!='front' else -5; y=-61-7*v
        o=.5+style.ornament
        _shape(c,(x,y),((x-5*o,y-4*o),(x-6*o,y-8*o),(x-4*o,y-10*o)),
               ((x+o,y-8*o),(x+3*o,y-4*o),(x,y)),fill=style.leaf_light,edge=style.leaf_dark,width=.8)
        if style.ornament>.65:
            r=(style.ornament-.65)/.35
            _shape(c,(x,y),((x+2*r,y-4*r),(x+6*r,y-5*r),(x+9*r,y-4*r)),
                   ((x+7*r,y-r),(x+4*r,y+r),(x,y)),fill=style.metal,edge=style.leaf_dark,width=.65)
    a=quant(q.alert,.5); h=quant(max(q.hurt,q.death),.5); s=quant(max(q.release,q.strike),.5)
    charge=quant(q.charge,.5)
    with c.part(prefix+'face',anchor,key=(view,a,h,s,charge),degrees=tilt):
        eyes={'side':[(8,-40,4.8)],'quarter':[(-1,-40,5.0),(14,-40,3.1)],
              'front':[(-7,-40,4.7),(7,-40,4.7)]}[view]
        for x,y,rx in eyes:
            rx *= style.eye_width
            ry=(style.eye_height+.8*a)*1.55
            if h>.25:
                c.line(_path((x-rx,y-1),((x-1,y+2),(x+1,y+2),(x+rx,y-1))),INK,1.25)
            else:
                # Almond-shaped lid, iris and narrow upper lash/eyelid.
                _shape(c,(x-rx,y),((x-rx*.45,y-ry*1.55),(x+rx*.48,y-ry*1.2),(x+rx,y-.2)),
                       ((x+rx*.38,y+ry),(x-rx*.4,y+ry),(x-rx,y)),fill='#f5e7d0',edge=INK,width=.85)
                ix=x+(.9 if view!='front' else 0.)
                c.oval((ix,y-.15),min(2.5,rx*.56),ry*.80,style.iris,None,.7)
                c.oval((ix+.1,y-.15),1.3,ry*.55,INK,None,.6)
                c.oval((ix+.5,y-.85),.52,.52,'#fff8e9',None,.5)
                c.line(_path((x-rx,y),((x-rx*.4,y-ry*1.5),(x+rx*.45,y-ry*1.15),(x+rx,y-.2))),INK,style.lid_width)
            slant=1.5*max(s,charge)*(1 if x<6 or view=='side' else -1)
            c.line(_path((x-rx,y-5-a-slant),((x-1,y-6-a),(x+1,y-5-a),(x+rx,y-4-a+slant))),style.hair_dark,style.brow_width)
        if view=='side':
            c.line([(15,-36),(17,-34),(14,-33)],style.skin_shade,.85); mouth=(12,-27)
        elif view=='quarter':
            c.line([(13,-37),(17,-33),(12,-32)],style.skin_shade,1.0); mouth=(10,-26)
        else:
            c.line([(-1,-37),(-2,-32),(1,-31),(3,-32)],style.skin_shade,1.0); mouth=(0,-26)
        x,y=mouth
        if h>.25 or s>.25:
            c.oval((x,y),2.8,2.1,style.hair_dark,INK,.85)
        else:
            c.line(_path((x-3,y),((x-1,y+.5),(x+1,y+.7),(x+3,y-.45))),style.hair_dark,.95)
        # Freckles belong to the shared woodland look.
        for x,y in ([(-3,-33),(1,-32),(5,-33)] if view!='front' else [(-11,-34),(-9,-33),(9,-33),(11,-34)]):
            c.oval((x,y),.48,.48,style.skin_shade,None,.5)


def _garments(c, view, q):
    style=c.style
    prefix='' if view=='side' else view+'_'
    sh=style.shoulders * {'side':.92,'quarter':1.0,'front':1.08}[view]; hip=style.hips * {'side':.95,'quarter':1.,'front':1.04}[view]
    waist=style.waist_width; chest=style.chest_fullness; ornament=style.ornament
    with c.part(prefix+'torso',key=view):
        c.oval((0,-17),6.5,11,style.skin,INK,1.2)
        # A soft woven vest. The silhouette is continuous, with embroidered
        # seams rather than separate armor-like leaf plates.
        _shape(c,(-12*sh,-22),((-5,-26),(9,-25),(13*sh,-19)),
               ((15*sh*chest,-12),(9*sh*waist,-3),(10*hip*waist,8)),
               ((14*hip,15),(12*hip,23),(0,24)),
               ((-11*hip,24),(-15*hip,18),(-13*hip,10)),
               ((-10*sh*waist,1),(-16*sh*chest,-12),(-12*sh,-22)),fill=style.leaf,width=1.45)
        _shape(c,(-10*sh,-19),((-5,-22),(0,-19),(3,-15)),
               ((6*chest,-5),(2*waist,3),(4*waist,9)),((-5*waist,11),(-10*waist,-1),(-10*sh,-19)),fill=style.leaf_light,edge=None)
        c.line([(-10*sh,-19),(0,-10),(12*sh,-18)],style.leaf_dark,1.3)
        c.line([(-10*sh,-19),(0,-11),(12*sh,-19)],style.metal,.85)
        # Same seams for all presets; vest darts gradually curve outward.
        h=style.hem_flare
        for sign in (-1,1):
            c.line(_path((sign*(4+5*h),-11),((sign*(3+2*h),-4),
                       (sign*(4+4*h),3),(sign*(2+3*h),9))),style.leaf_dark,.85)
        for y in (-5,1,7):
            c.oval((0,y),.4+.7*ornament,.4+.7*ornament,style.metal,None,.6)
        c.poly([(-13*hip,9),(13*hip,7),(14*hip,12),(-14*hip,15)],style.cloth,INK,1.15)
        c.oval((5 if view!='front' else 0,11),2.2+2*ornament,2.+2*ornament,style.metal,INK,.9)
        # Collar brooch and subtle embroidery distinguish woven plant cloth
        # from armor. All lines stay inside the projected vest.
        cx=2 if view!='front' else 0
        c.oval((cx,-11),1.1+1.6*ornament,1.4+2*ornament,style.metal,style.leaf_dark,.75)
        c.oval((cx,-11),.45+.8*ornament,.6+1.3*ornament,style.leaf_light,None,.5)
        if ornament>.65:
            r=(ornament-.65)/.35
            for sign in (-1,1):
                c.line(_path((cx+sign*3,-11),((cx+sign*5,-10-r*3),(cx+sign*7,-14),(cx+sign*9,-16))),style.metal,.5+.5*r)
        for x in (-7,7):
            c.line([(x,-7),(x-1,-4),(x,-2)],style.leaf_light,.7)
    # Five woven panels have shared topology: short tunic at one endpoint,
    # intermediate leaf hem at the middle, long overlapping petals at the
    # other. The silhouette changes continuously; the sash is always present.
    anchor=(0,12)
    with c.part(prefix+'petal_hem',anchor,key=view,degrees=4*math.sin(q.p)-10*q.travel+8*q.recoil):
        h=style.hem_length; f=style.hem_flare
        projection={'side':.88,'quarter':.96,'front':1.}[view]*style.hips
        for j in (-2,2,-1,1,0):
            x=j*(5+1.2*f)*projection; y=12+3*(1-abs(j)/2)
            L=(10+9*h) if abs(j)==2 else ((12+13*h) if j else 13+9*h)
            w=(4.8+1.0*f)*projection
            # The leaf point gradually replaces the short rounded tunic hem.
            _shape(c,(x-w,y),((x-w*1.45,y+L*.35),(x-w*1.25,y+L*.76),(x-2*f,y+L)),
                   ((x+w*(.78-.2*f),y+L*(.97-.18*f)),(x+w*1.35,y+L*.4),(x+w,y)),
                   ((x+1,y-2),(x-3,y-2),(x-w,y)),
                   fill=style.leaf if j else _lerp_color(style.cloth,style.leaf_light,h),edge=INK,width=1.0)
            c.line(_path((x,y+2),((x-1,y+L*.4),(x-2*f,y+L*.7),(x-2*f,y+L-3))),style.leaf_dark,.8)
            c.line(_path((x-w*.5,y+4),((x-w*.65,y+L*.35),(x-w*.55,y+L*.55),(x-w*.4,y+L*.65))),style.leaf_light,.75)


def _leg(c, prefix, side, hip, knee, foot, q):
    style=c.style
    name=prefix+side+'_leg'
    angle=math.degrees(math.atan2(foot[1]-knee[1],foot[0]-knee[0]))
    # Shoe rotation has its own pivot rather than stretching the toes.
    with c.part(name+'_foot',foot,key='shoe',degrees=(angle-90)*.48):
        x,y=foot
        if prefix=='front_':
            # Toes point toward the viewer and a little outward.
            sign=1 if side=='far' else -1
            def F(a,b): return (x+sign*a,y+b)
            _shape(c,F(-3,-5),(F(1,-5),F(5,-3),F(5,0)),
                   (F(8,2),F(10,5),F(7,7)),(F(3,9),F(-5,9),F(-6,5)),
                   (F(-6,1),F(-4,-2),F(-3,-5)),fill=style.boot,width=1.3)
            c.line([F(-3,0),F(1,1),F(5,1)],style.metal,.95)
        elif prefix=='quarter_':
            _shape(c,(x-4,y-4),((x+1,y-5),(x+4,y-1),(x+5,y+1)),
                   ((x+10,y+3),(x+13,y+2),(x+12,y+5)),((x+8,y+9),(x-2,y+9),(x-5,y+6)),
                   ((x-7,y+2),(x-4,y-1),(x-4,y-4)),fill=style.boot,width=1.3)
            c.line([(x-3,y),(x+1,y+2),(x+5,y+3)],style.metal,.95)
        else:
            _shape(c,(x-4,y-3),((x-1,y-4),(x+4,y-1),(x+7,y+2)),
                   ((x+10,y+3),(x+11,y+2),(x+12,y+3)),((x+13,y+7),(x+4,y+7),(x-5,y+5)),
                   ((x-7,y+2),(x-5,y-1),(x-4,y-3)),fill=style.boot,width=1.3)
            c.line([(x-3,y),(x+1,y+2),(x+5,y+2)],style.metal,.95)
    chain(c,name,[hip,knee,foot],tuple(x*style.limb_width for x in (5.8,4.5,3.0)),style.cloth,'#ae906b',INK,bulk=1.12)


def _arm(c,prefix,side,shoulder,elbow,hand,q):
    style=c.style
    name=prefix+side+'_arm'
    dx,dy=sub(hand,elbow)
    a=math.degrees(math.atan2(dy,dx))
    open_hand=quant(max(q.charge,q.release,q.strike,q.alert,q.hurt),.5)
    with c.part(name+'_hand',hand,key=open_hand,degrees=a):
        x,y=hand
        c.oval((x+1,y),4.5,3.6,style.skin,INK,1.25)
        for k in range(3):
            v=(k-1)*2.2
            tip=(x+6.5+2*open_hand-abs(k-1),y+v*(1+.5*open_hand))
            c.line([(x+1.9,y+v),tip],INK,2.1)
            c.line([(x+1.9,y+v),tip],style.skin_light,1.05)
        c.line([(x-1,y-1),(x+2,y-4-open_hand)],INK,2.1)
        c.line([(x-1,y-1),(x+2,y-4-open_hand)],style.skin,1.05)
    chain(c,name,[shoulder,elbow,hand],tuple(x*style.limb_width for x in (4.6,3.8,2.7)),style.skin,style.skin_light,INK,bulk=1.14)
    with c.part(name+'_sleeve',shoulder,key='leaf',degrees=math.degrees(math.atan2(elbow[1]-shoulder[1],elbow[0]-shoulder[0]))-90):
        x,y=shoulder
        _shape(c,(x-5,y-3),((x-7,y+1),(x-5,y+7),(x-1,y+10)),
               ((x+4,y+7),(x+7,y+1),(x+5,y-3)),((x+1,y-5),(x-2,y-5),(x-5,y-3)),fill=style.leaf,width=1.1)
        c.line([(x-1,y),(x-1,y+7)],style.leaf_light,.9)


def _joint_targets(view,q,style):
    # Side, quarter and front landmarks are authored explicitly. No affine
    # character projection or reflection from side to quarter is used.
    if view=='front':
        legs=[((8,20),(13,40),(10,57)),((-8,20),(-13,40),(-14,57))]
        arms=[((12,-17),(22,-2),(27,13)),((-12,-17),(-22,-2),(-27,13))]
    elif view=='quarter':
        legs=[((8,19),(17,35),(14,52)),((-7,21),(-9,42),(-5,58))]
        arms=[((11,-18),(26,-4),(29,13)),((-13,-17),(-21,1),(-14,17))]
    else:
        p=q.p; v=q.travel
        sway=math.sin(p); lift=math.sin(p+.8)
        legs=[((7,19),(14-13*v+3*sway,35-4*v),(12-23*v,52-4*v)),
              ((-8,20),(-5-14*v-3*sway,40-5*v),(-9-25*v,57-4*v+2*lift))]
        arms=[((10,-17),(19+2*sway,-1),(23+2*sway,13)),
              ((-12,-17),(-21-7*v,1-3*sway),(-14-12*v,18-2*sway))]
        cast=q.charge; release=q.release; strike=q.strike; d=q.death; h=q.hurt
        far_elbow=add(arms[0][1],(4*cast-2*release+4*q.alert, -9*cast-9*q.alert+6*d))
        far_hand=add(arms[0][2],(9*cast-8*release+5*q.alert+6*d,-18*cast-15*q.alert+5*d))
        near_elbow=add(arms[1][1],(19*cast+27*release+30*strike-5*h-8*q.palm_load,
                                  -8*cast-8*release-8*strike+9*d-10*q.palm_load))
        near_hand=add(arms[1][2],(37*cast+51*release+43*strike-8*h-8*d-13*q.palm_load,
                                 -14*cast-24*release-24*strike+9*d-18*q.palm_load))
        arms=[(arms[0][0],far_elbow,far_hand),(arms[1][0],near_elbow,near_hand)]
        legs=[(hip,add(knee,(8*cast+5*release-7*d,-6*cast-3*release+4*d)),
               add(foot,(3*cast-10*release-12*d,-11*cast-5*release+8*d))) for hip,knee,foot in legs]
    # Scale the proximal attachments only. End-effector casting targets and
    # muzzle alignment are unchanged, and the view landmarks remain authored.
    legs=[((hip[0]*style.hips,hip[1]),knee,foot) for hip,knee,foot in legs]
    arms=[((sh[0]*style.shoulders,sh[1]),elbow,hand) for sh,elbow,hand in arms]
    return legs,arms


def _paint(view,q,style=DEFAULT_STYLE):
    prefix='' if view=='side' else view+'_'
    c=ImpScene(style,FRAME_SIZE,(ORIGIN[0],ORIGIN[1]+q.bob),q.pitch)
    c.contour=(INK,'#2a1428',1.45)  # the ink of the cartoon people
    c.style=style
    _wings(c,view,q)
    _braids(c,view,q)
    legs,arms=_joint_targets(view,q,style)
    _leg(c,prefix,'far',*legs[0],q)
    _arm(c,prefix,'far',*arms[0],q)
    _leg(c,prefix,'near',*legs[1],q)
    _garments(c,view,q)
    charge=quant(q.charge,.25)
    if charge>0:
        # A held light, never a baked flying projectile.
        with c.part('held_mote',(29,0),key=charge):
            r=3.5+5*charge
            c.oval((29,0),r,r,'#a8c7a5','#678d69',1.1)
            star(c,(29,0),r*.88,'#f1e6a9',None,4,angle=45)
            c.oval((29,0),2.3,2.3,'#fff6cb',None,1.)
    _arm(c,prefix,'near',*arms[1],q)
    _head(c,view,q)
    return c.finish()


def _view_frame(quarter=False,style=DEFAULT_STYLE):
    return _paint('quarter' if quarter else 'front',Pose(),style)


def _render_frame(anim,i,n,style=DEFAULT_STYLE):
    if anim=='turnaround':
        return turn_frame(i,n,lambda:_render_frame('idle',0,16,style),lambda:_view_frame(style=style),lambda:_view_frame(True,style),BODY_BOX)
    return _paint('side',_pose(anim,i,n),style)


def palm_hitbox(frame):
    count = next(n for name,n,_ in ROWS if name == 'attack_side')
    frames = [{'poly': []} for _ in range(count)]
    outline = [(-4,-4), (5,-4), (10,-3), (10,3), (5,4), (-4,4)]
    for i in (5, 6, 7):
        with recorded_paint(paint=False) as record:
            image = frame('attack_side', i, count)
        palm = next(part for part in record.ops_for(image) if part.name == 'near_arm_hand')
        frames[i]['poly'] = [add(palm.world, rot(p, palm.degrees)) for p in outline]
    return {'frames': frames, 'poly': convex_hull(p for frame in frames for p in frame['poly'])}


TRACK_PARENTS={'head':'torso','face':'head','hair_back':'head','hair_crown':'head','near_braid':'head','petal_hem':'torso'}
for side in ('far','near'):
    for tier in ('upper','lower'):
        TRACK_PARENTS[f'{side}_{tier}_wing']='torso'
    for limb,tip in (('leg','foot'),('arm','hand')):
        p=f'{side}_{limb}'
        TRACK_PARENTS[p+'_upper']='torso'
        TRACK_PARENTS[p+'_lower']=p+'_upper'
        TRACK_PARENTS[p+'_'+tip]=p+'_lower'
    TRACK_PARENTS[f'{side}_arm_sleeve']=f'{side}_arm_upper'


def render_variant(style,out_dir,**opts):
    del opts
    out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True)
    transform={}
    def frame(anim,i,n):
        return _render_frame(anim,i,n,style)
    palm = palm_hitbox(frame)
    out=build_sheet(target=style.target,rows=ROWS,render_fn=frame,
        out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,
        actor_metadata=actor_metadata(style),body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
        animation_key_map={name:name for name,_,_ in ROWS},pose_bodies='authored',
        attack_hitboxes={'attack_side': palm, 'air_forward': palm},
        sits_on_ground=False,parts=True,frame_transform_out=transform,track_parents=TRACK_PARENTS)
    parts=publish_rig_flipbook(style.target,ROWS,frame,out,transform,out_dir)
    return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)] + list(parts.values())


def render(out_dir,**opts):
    return render_variant(DEFAULT_STYLE,out_dir,**opts)
