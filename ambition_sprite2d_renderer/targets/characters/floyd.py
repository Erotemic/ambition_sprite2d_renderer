"""Floyd, the ridge-headed laboratory technician at Castle Godwin.

The common chargen body and motion library supply the articulated body. The
head art is original to Floyd. Each view has separate eye, brow, mouth and
blink parts on the head bone. The uniform details follow the shirt surface.
"""
from __future__ import annotations

from dataclasses import replace
from pathlib import Path

from ...chargen import extras, face, rig, sheets
from ...chargen.body import build
from ...chargen.drawkit import Part
from ...chargen.garment import fitted_top
from ...chargen.motion import build_library, library_clips
from ...chargen.spec import Body, CharacterSpec, Face, Hair, Outfit, Palette, check
from ...chargen.svgout import SvgFragment

TARGET_NAME = 'floyd'
DISPLAY_NAME = 'Floyd'
SKIN = '#b4bb63'
LIGHT = '#d3d58a'
MID = '#939d4d'
DARK = '#69753d'
INK = '#302c26'
# Castle Godwin's standard uniform palette, from fascist_enforcer.
CLOTH = '#626e5c'
CLOTH_DARK = '#424c40'
CLOTH_LIGHT = '#88947e'
TROUSERS = '#5a6456'
BOOT = '#322e36'
COLLAR = '#303e34'
METAL = '#c4c2ba'
ROWS = (*sheets.TOWNSFOLK_ROWS, 'talk_afraid', 'talk_sad', 'talk_happy', 'think')


def character_spec():
    return check(CharacterSpec(name=DISPLAY_NAME, base='slim_male', family='crew_tailored',
        body=Body(height_cm=168, head=.173, shoulders=.91, chest=.90, waist=.87,
                  hips=.92, legs=1.04, arms=1.02, neck=1.12, limbs=.91,
                  age=.25, open_hand_roll='natural', rest_hand_style='graceful'),
        face=Face(eye_shape='almond', jaw='pointed'), hair=Hair(style='bald'),
        palette=Palette(skin=SKIN, hair=MID, eyes='#41372d'),
        outfit=Outfit(top='tunic', sleeves='long', neckline='crew', top_color=CLOTH,
                      top_fit='regular', tunic_extension=0.0, outer='none',
                      bottom='trousers', bottom_color=TROUSERS,
                      fit='baggy', shoes='boots', shoe_style='chunky', shoe_color=BOOT,
                      accent_color=METAL, accessories=['belt'], sleeve_joint_ink='continuous')))


ACTOR_METADATA = sheets.actor_metadata(character_spec(), character_id='npc_floyd',
    description='A quiet green-skinned extraterrestrial technician with swept-back cranial ridges. '
                'He wears the Castle Godwin staff uniform and works for Dr. Strangecharm. '
                'He wants stable employment, not prestige.')
ACTOR_METADATA['body']['traits'] += ['alien', 'castle_godwin', 'story']
ACTOR_METADATA['tags'] += ['alien', 'castle_godwin', 'story']
ACTOR_METADATA['brain']['default_preset'] = 'stand_still'
ACTOR_METADATA['actions']['default_preset'] = 'bare_hands'
ACTOR_METADATA['animation_bindings']['interaction.use'] = {'animation': 'interact', 'events': []}
ACTOR_METADATA['animation_bindings']['locomotion.turnaround'] = {'animation': 'turnaround', 'events': []}


def path(d, fill='none', stroke=INK, width=1.0):
    return (f'<path d="{d}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" '
            'stroke-linecap="round" stroke-linejoin="round"/>')


def oval(x, y, rx, ry, fill, stroke='none', width=.7):
    return (f'<ellipse cx="{x:.3f}" cy="{y:.3f}" rx="{rx:.3f}" ry="{ry:.3f}" '
            f'fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')


# The local origin is the neck pivot. All five drawings use the same scale.
# The lobes are connected anatomical ridges, not hair or ears.
# Paint the far lobes first and keep the central head mass continuous.

def ridges(view):
    if view == 'front':
        return ''.join([
            path('M-3 -20 Q-15 -32 -19 -24 Q-19 -21 -9 -13 L-3 -15 Z', DARK),
            path('M3 -20 Q15 -32 19 -24 Q19 -21 9 -13 L3 -15 Z', DARK),
            path('M-2 -22 Q-9 -36 -14 -31 Q-17 -27 -7 -16 L-1 -16 Z', MID),
            path('M2 -22 Q9 -36 14 -31 Q17 -27 7 -16 L1 -16 Z', MID),
            path('M-5 -21 Q-9 -33 -3 -34 Q1 -33 1 -22 Z', SKIN),
            path('M5 -21 Q9 -33 3 -34 Q-1 -33 -1 -22 Z', SKIN),
            path('M-3 -22 Q-5 -35 0 -35 Q5 -34 3 -22 Z', LIGHT),
        ])
    if view == 'back':
        return ''.join([
            path('M-7 -10 Q-20 -20 -19 -25 Q-18 -29 -11 -25 Q-5 -21 -2 -12 Z', DARK),
            path('M7 -10 Q20 -20 19 -25 Q18 -29 11 -25 Q5 -21 2 -12 Z', DARK),
            path('M-2 -9 Q-18 -28 -13 -32 Q-9 -35 -5 -28 L3 -11 Z', MID),
            path('M2 -9 Q18 -28 13 -32 Q9 -35 5 -28 L-3 -11 Z', MID),
            path('M-3 -10 Q-10 -29 -6 -34 Q-3 -36 0 -29 L3 -10 Z', SKIN),
            path('M3 -10 Q10 -29 6 -34 Q3 -36 0 -29 L-3 -10 Z', SKIN),
            path('M-2 -10 Q-5 -30 0 -36 Q5 -30 2 -10 Z', LIGHT),
        ])
    # The same ridge family is foreshortened at each oblique angle.
    # These contours point backwards (toward negative x in right-facing art).
    if view == 'front_3q':
        return ''.join([
            path('M2 -12 Q-14 -19 -21 -14 Q-21 -20 -14 -25 L4 -25 Z', DARK),
            path('M2 -15 Q-17 -27 -23 -21 Q-24 -27 -12 -31 L5 -27 Z', MID),
            path('M4 -20 Q-13 -34 -21 -28 Q-21 -34 -9 -34 L8 -27 Z', SKIN),
            path('M8 -22 Q-5 -35 -14 -34 Q-12 -39 -2 -35 Q6 -34 11 -27 Z', LIGHT),
            path('M11 -22 Q4 -34 -3 -35 Q5 -38 13 -28 Z', SKIN),
        ])
    if view == 'side':
        return ''.join([
            path('M3 -9 Q-12 -15 -21 -9 Q-21 -15 -16 -19 L6 -24 Z', DARK),
            path('M5 -13 Q-14 -24 -25 -17 Q-25 -24 -12 -27 L8 -27 Z', MID),
            path('M8 -17 Q-12 -31 -27 -24 Q-26 -31 -10 -33 L10 -29 Z', SKIN),
            path('M12 -22 Q-6 -36 -22 -30 Q-17 -37 -6 -36 Q6 -36 14 -28 Z', LIGHT),
            path('M14 -22 Q5 -33 -6 -36 Q5 -37 13 -31 L17 -25 Z', SKIN),
        ])
    return ''.join([
        path('M5 -9 Q-11 -17 -19 -11 Q-20 -18 -10 -23 L8 -25 Z', DARK),
        path('M6 -13 Q-14 -24 -23 -19 Q-23 -27 -10 -30 L10 -27 Z', MID),
        path('M9 -17 Q-8 -33 -20 -27 Q-17 -35 -7 -35 L12 -28 Z', SKIN),
        path('M12 -22 Q-3 -36 -12 -34 Q-5 -39 4 -34 L15 -28 Z', LIGHT),
        path('M11 -13 Q15 -26 8 -34 Q20 -33 18 -22 L13 -11 Z', MID),
    ])


def skull(view):
    # Floyd has no external nose. Use a continuous face contour in each view.
    if view == 'front':
        return (ridges(view) +
            path('M-11 -27 Q0 -32 11 -27 Q16 -23 14 -16 Q12 -9 7 -5 L4 1 L-4 1 L-7 -5 Q-12 -9 -14 -16 Q-16 -23 -11 -27 Z', SKIN, width=1.35) +
            path('M-13 -19 Q-10 -13 -7 -10 L-4 -2 Q-8 -4 -11 -8 Q-14 -12 -14 -16 Z', MID, 'none') +
            path('M13 -22 Q12 -12 7 -6 L4 -1 L2 -2 Q7 -10 8 -20 Z', LIGHT, 'none'))
    if view == 'back':
        return (path('M-11 -25 Q0 -31 11 -25 Q15 -18 11 -9 L5 1 L-5 1 L-11 -9 Q-15 -18 -11 -25 Z', MID, width=1.3)
                + ridges(view) + path('M-5 -9 Q0 -6 5 -9 L4 0 L-4 0 Z', SKIN, 'none'))
    if view == 'back_3q':
        return (path('M-9 -25 Q4 -32 14 -24 Q17 -17 10 -9 L5 1 L-5 1 L-9 -9 Q-15 -16 -9 -25 Z', MID, width=1.3)
                + ridges(view) + path('M3 -9 Q8 -9 11 -13 L5 1 L0 1 Z', SKIN, 'none'))
    if view == 'side':
        return (ridges(view) +
            path('M-7 -27 Q1 -33 12 -28 Q17 -25 17 -19 C17 -15 16.3 -11 15 -8 Q14 -4 9 -3 L6 1 L-4 1 L-5 -7 Q-12 -12 -10 -21 Z', SKIN, width=1.35) +
            path('M-9 -22 Q-5 -16 -2 -14 L1 -6 L-2 0 L-4 0 L-5 -7 Q-11 -13 -10 -20 Z', MID, 'none') +
            path('M-5 -24 Q6 -31 13 -25 L14 -22 Q5 -26 -5 -22 Z', LIGHT, 'none'))
    return (ridges(view) +
        path('M-10 -26 Q1 -33 11 -28 Q17 -24 16 -17 C15.8 -12.5 13.5 -7 9 -4 L5 1 L-4 1 L-7 -8 Q-14 -14 -13 -20 Z', SKIN, width=1.35) +
        path('M-12 -21 Q-9 -15 -5 -12 L-3 -5 L-4 0 L-7 -8 Q-13 -14 -13 -19 Z', MID, 'none') +
        path('M-6 -26 Q4 -31 12 -25 L14 -22 Q5 -27 -6 -24 Z', LIGHT, 'none'))


# Eye sockets are separate from the animated lids. Their centers are in the
# same neck-local units as the skull. Rear views have no visible face.
EYES = {
    'front': ((-6.8,-17.1,4.8,3.6), (6.8,-17.1,4.8,3.6)),
    'front_3q': ((-.9,-17.5,5.7,3.9),(11.7,-18.1,2.75,3.2)),
    'side': ((8.9,-18.0,5.3,3.8),),
}
MOUTHS = {'front': (0,-6.3,4.1), 'front_3q': (7.5,-6.6,3.4), 'side': (10.8,-7.0,2.7)}


def eyes(view, e, closed=False):
    out = []
    for x,y,rx,ry in EYES[view]:
        # A lifted outer corner and low upper lid give the resting look.
        lid = max(-.5, min(.9, e.lid + .21))
        h = max(.2, ry * (1 - .66*lid - .48*e.squint))
        if closed:
            out += [path(f'M{x-rx-0.9} {y} Q{x} {y-ry-1.8} {x+rx+0.9} {y} '
                         f'Q{x+rx+0.3} {y+ry+1.8} {x-rx-.9} {y+ry+1.3} Z', SKIN, 'none'),
                    path(f'M{x-rx} {y-.1} Q{x} {y+1.4} {x+rx} {y-.7}', 'none', INK, .85)]
            continue
        out.append(path(f'M{x-rx} {y+.15} Q{x-rx*.15} {y-h*1.95} {x+rx} {y-.4} '
                        f'Q{x+rx*.30} {y+h*1.4} {x-rx} {y+.15} Z', '#f8eed4', width=.88))
        # The narrow iris is on the forward side; gaze moves it without
        # covering the sclera. Small eyes stay readable at sprite scale.
        bias = (.29 if view != 'front' else .06) + .25*e.gaze[0]
        px = x + rx*max(-.45,min(.60,bias))
        py = y - .36 - .45*e.gaze[1]
        pr = min(1.35*e.pupil, h*.73)
        out.append(oval(px,py,pr,max(.35,min(h*.86,1.95*e.pupil)), '#493d29'))
        out.append(oval(px+.18,py-.5,.33,.38,'#fff9e7'))
    return ''.join(out)


def brows(view,e):
    out=[]
    for x,y,rx,ry in EYES[view]:
        lift=e.brow_raise*1.5
        tilt=e.brow_inner*(.9 if x<=0 or view=='side' else -.9)
        yy=y-ry-1.6-lift
        out.append(path(f'M{x-rx-.3} {yy+tilt+.3} Q{x-.4} {yy-1.8} {x+rx+.15} {yy-tilt}',
                        'none', DARK, 1.4))
    return ''.join(out)


def mouth(view,e):
    x,y,w=MOUTHS[view]
    w*=1+.27*e.wide-.25*e.round
    a=y-e.smile*1.4
    b=y+.42-e.smile*.9-e.skew*.8
    if e.open < .14:
        return path(f'M{x-w} {a} Q{x} {y-.18+e.smile*.65} {x+w} {b}', 'none', INK, .9)
    h=1.15+e.open*3.9
    d=f'M{x-w} {a} Q{x} {y-1.1} {x+w} {b} Q{x+w*.65} {y+h} {x} {y+h} Q{x-w*.65} {y+h} {x-w} {a} Z'
    art=path(d,'#513a3b',width=.8)
    if e.teeth>.4:
        art+=path(f'M{x-w*.70} {y-.1} Q{x} {y-.6} {x+w*.70} {y-.1} L{x+w*.48} {y+1.2} L{x-w*.48} {y+1.2} Z','#eee5c9','none')
    return art


def head_parts(ctx, parts, joints):
    view=ctx.view.key
    s=ctx.fig.hh/29.0*ctx.cv.unit
    x,y=ctx.cv.xy(joints['neck'])
    tf=f'translate({x:.6f} {y:.6f}) scale({s:.7f})'
    out=list(parts)
    def add(name,z,xml,channel=None,default=None):
        if xml:
            out.append(Part(name,'head',z,[SvgFragment(xml,tf)],name.replace('_',' '),channel,default))
    add('head',50,skull(view))
    if view not in EYES:
        return out
    for name,e in face.FACES.items():
        en,bn=face.eyes_part(name),face.brows_part(name)
        add(en,54.2,eyes(view,e),en+'_vis',int(name=='neutral'))
        add(bn,54.3,brows(view,e),bn+'_vis',int(name=='neutral'))
    for name in face.TALKING:
        for vis in face.VISEMES:
            mn=face.mouth_part(name,vis)
            add(mn,54.6,mouth(view,face.with_viseme(face.FACES[name],vis)),mn+'_vis',int((name,vis)==('neutral','rest')))
    add('face_blink',55.9,eyes(view,face.NEUTRAL,closed=True),'face_blink_vis',0)
    return out


def uniform_details(ctx, zmap):
    """Godwin technician's tunic, with the existing faction's single armband.

    Use the same colors and fictional emblem as the Enforcer, but no cap,
    combat cross-strap, gloves or officer rank. Badge and pens remain staff
    equipment. All details ride the garment surface or the arm bone.
    """
    from math import cos, sin, radians, pi
    from ...evil_faction_mark import mark_points
    from ...chargen.drawkit import SIDES, shaded_region, surface_polyline
    from ...chargen.geometry import lerp, add3, scale3
    from ...chargen.limbs import arm_profile
    from ...chargen.wear import _sleeve_profile, _sleeve_fabric

    fit, shell = fitted_top(ctx)
    f, T, k = ctx.fig, ctx.fig.T, ctx.fig.k
    pt = ctx.new()
    def project(a,y):
        return ctx.p(shell.point(a*ctx.view.lateral,y,.34*k))
    def region(a0,a1,y0,y1,col,ink=True):
        pt.region([[project(a0,y0),project(a1,y0),project(a1,y1),project(a0,y1)]],col,ink=ink,outline=.30)
    def pocket(a,y,h):
        region(a-15,a+15,y,y+h,CLOTH_DARK)
        region(a-13,a+13,y+.015*T,y+h-.012*T,CLOTH,False)
        pts=[project(a-16,y-.012*T),project(a+16,y-.012*T),
             project(a+15,y+.039*T),project(a,y+.058*T),project(a-15,y+.039*T)]
        pt.region([pts],CLOTH_LIGHT,outline=.23)
        pt.dot(project(a,y+.032*T),.38*k,METAL)
    # Four tunic pockets, each projected onto the cloth rather than floating.
    y=f.y_chest+.045*T
    for side in (-1,1):
        a=side*34
        if ctx.view.facing(a*ctx.view.lateral)<.28:
            continue
        pocket(a,y,.16*T)
        pocket(a,f.y_belt+.075*T,.13*T)
        if side==1:
            region(a-9,a+9,y+.020*T,y+.165*T,'#e7dcc3')
            region(a-3,a+3,y-.018*T,y+.023*T,METAL)
            pt.line([project(a-5,y+.096*T),project(a+5,y+.096*T)],'#78675c',.42,smooth=False)
            pt.line([project(a-5,y+.126*T),project(a+3,y+.126*T)],'#78675c',.38,smooth=False)
        else:
            for offset,color in ((-5,'#5988a2'),(5,'#a55253')):
                region(a+offset-2,a+offset+2,y-.07*T,y+.025*T,color)
    # The stand-collar tunic closes down the front with dull metal buttons.
    surface_polyline(ctx,pt,shell,[(0.,f.y_nb+.07*T),(0.,f.y_belt-.05*T)],CLOTH_DARK,.42)
    surface_polyline(ctx,pt,shell,[(0.,f.y_belt+.055*T),(0.,f.y_crotch-.025*T)],CLOTH_DARK,.42)
    if ctx.view.facing(0.)>.27:
        for q in (.13,.26,.39,.52):
            yy=f.y_nb+q*T
            if yy<f.y_belt-.06*T:
                pt.dot(project(0.,yy),.45*k,METAL)
        # Plain rectangular buckle, not an officer's gold clasp.
        yy=f.y_belt
        pt.region([[project(-8,yy-.033*T),project(8,yy-.033*T),
                    project(8,yy+.033*T),project(-8,yy+.033*T)]],METAL,outline=.24)
    out=[Part('floyd_tunic_details','torso',33.4,pt.els,'Tunic pockets, staff pass, buttons and buckle')]
    # The standing collar sits around the base of the neck, clear of the
    # original, nose-less head. Keep the skin visible above it.
    neck=f.neck.shell(.65*k)
    y0=max(neck.top, f.y_nb-3.8*k)
    y1=min(neck.bottom,f.y_nb+.2*k)
    if y1>y0:
        pt=ctx.new()
        shaded_region(ctx,pt,neck,y0,y1,COLLAR,lit=True,shade_frac=.12)
        surface_polyline(ctx,pt,neck,[(a,y0+.35*k) for a in range(-180,181,5)],CLOTH_LIGHT,.25)
        if ctx.view.facing(0.)>.28:
            surface_polyline(ctx,pt,neck,[(0.,y0+.35*k),(0.,y1-.3*k)],CLOTH_DARK,.35)
        out.append(Part('floyd_stand_collar','torso',34.0,pt.els,'Dark uniform stand collar'))

    # One red band on the anatomical LEFT arm. The opposite-facing rig
    # swaps its construction side before the renderer flips the image.
    for depth,side,sgn in SIDES:
        if sgn != ctx.view.lateral:
            continue
        sleeve=_sleeve_profile(arm_profile(f,side,True),f,fit.sleeve_add,
                               fit.sleeve_wide,_sleeve_fabric(f,'top')).shell(.20*k,.20*k)
        lo,hi=.28,.51
        pt=ctx.new()
        band=sleeve.outline(ctx.view,lo,hi,round_a=False,round_b=False)
        pt.region([band.polygon],'#b82428',outline=.36)
        pt.line(sleeve.outline(ctx.view,lo,lo+.035,round_a=False,round_b=False).end_cap,'#d75655',.26,smooth=False)
        # The same existing fictional Compressed mark as on Godwin's banners.
        # Put the roundel on the forward-outward side of this sleeve. On a
        # hidden or grazing face omit it, not the band itself.
        center=sgn*65.
        if ctx.view.facing(center)>.34:
            lateral,forward=sleeve.frame
            def at(x,y):
                t=(lo+hi)/2+y*.084
                ang=radians(center+sgn*x*22.)
                base=tuple(lerp(a,b,t) for a,b in zip(sleeve.a,sleeve.b))
                r,d=sleeve.radii(t)
                return ctx.p(add3(add3(base,scale3(lateral,(r+.16*k)*sin(ang))),scale3(forward,(d+.16*k)*cos(ang))))
            disc=[at(cos(i*2*pi/40),sin(i*2*pi/40)) for i in range(40)]
            pt.region([disc],'#f6f4ee',outline=.24)
            pt.flat([[at(x,y) for x,y in mark_points((0.,0.),.78)]],'#161418',smooth=False)
        bone=f'{depth}_arm_u'
        out.append(Part('floyd_faction_armband',bone,zmap[bone]+.75,pt.els,'Godwin faction armband'))
    return out


#: How much farther forward (cm) the far hand rests.
FAR_HAND_CLEARANCE = 6.5


def motion_library(spec):
    clips=build_library(build(spec))
    # Reduce the broad social gestures. He still speaks and uses his hands,
    # but does not perform like the Doctor.
    for name in ('talk','talk_afraid','talk_sad','talk_happy'):
        clip=clips[name]
        keys=[]
        for t,p in clip.keys:
            hands=dict(p.hands)
            hand=hands['right']
            # Blend the right hand toward its low rest position.
            rest=clip.keys[0][1].hands['right']
            hands['right']=replace(hand,at=tuple(.48*a+.52*b for a,b in zip(hand.at,rest.at)))
            keys.append((t,replace(p,hands=hands,lean=p.lean*.65)))
        clips[name]=replace(clip,keys=keys)
    # His trousers are baggy: at rest the far hand hangs clear in front of
    # them, not half inside the cloth.
    for name in ('idle','idle_side'):
        clip=clips[name]
        keys=[]
        for t,p in clip.keys:
            hands=dict(p.hands); hand=hands['left']; x,down,fwd=hand.at
            hands['left']=replace(hand,at=(x,down*.985,fwd+FAR_HAND_CLEARANCE))
            keys.append((t,replace(p,hands=hands)))
        clips[name]=replace(clip,keys=keys)
    return clips


def write(out_dir, *, rows=ROWS):
    spec=character_spec()
    library=motion_library(spec)
    # The staff pass is one-sided. Build both figure facings with the same
    # clips, using the existing mirror-art mechanism instead of swapping it.
    def compile_view(fig,view,doc,names=None):
        return library_clips(fig,view,doc,names,library=library)
    with extras.using(uniform_details,head=head_parts):
        files=rig.write_character(spec,Path(out_dir),rows=rows,library=library,
                                   clips=compile_view,mirror_clips=compile_view)
    return files


def render(out_dir, **opts):
    del opts
    spec=character_spec()
    files=write(out_dir)
    return sheets.publish_sheet(spec,Path(out_dir),files.rigs,target=TARGET_NAME,
                                metadata=ACTOR_METADATA,rows=ROWS,mirrored=files.mirrored_rigs)


def render_canonical(out_dir, **opts):
    del opts
    with extras.using(uniform_details,head=head_parts):
        return sheets.write_idle_canonical(TARGET_NAME,character_spec(),Path(out_dir))
