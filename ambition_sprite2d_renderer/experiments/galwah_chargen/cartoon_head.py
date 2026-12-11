"""Galwah's original facial painters and matching directional head cels."""
from __future__ import annotations

from ...chargen import face
from ...chargen.drawkit import Part
from ...chargen.legacy_vector import VectorKit
from ...chargen.svgout import SvgFragment
from ...targets.characters import galwah as old
from ...targets.characters import _person_rig as R


# Hair is an independently removable vector layer on a normal skull.
# The outer lock tips and the scalp-facing hairline form a closed outline;
# neither is ever added to the skin silhouette.
HAIR_MID=(65,47,43,255)
HAIR_GLEAM=(104,76,64,255)


def curve(start, *segments):
    """Sample connected cubics, retaining deliberately sharp lock tips."""
    out=[start]
    for a,b,c in segments:
        q=out[-1]
        for i in range(1,9):
            t=i/8.;u=1.-t
            out.append(tuple(u**3*q[j]+3*u*u*t*a[j]+3*u*t*t*b[j]+t**3*c[j] for j in range(2)))
    return out


# Start at the right temple. Tips rise and sweep left, with curved roots
# rather than the straight triangles of the previous crown. The longer
# nape locks are part of the same side/three-quarter profile.
_SWEEP=curve((8.6,-5.9),
    ((11.,-8.4),(10.1,-11.8),(8.7,-14.1)),
    ((8.2,-12.0),(6.8,-11.3),(5.2,-11.9)),
    ((5.7,-14.5),(3.2,-16.8),(1.0,-18.0)),
    ((1.5,-15.4),(-.9,-13.7),(-2.8,-14.0)),
    ((-3.5,-16.6),(-6.0,-17.3),(-8.4,-17.0)),
    ((-6.6,-15.5),(-7.4,-12.9),(-9.7,-12.2)),
    ((-11.,-13.2),(-12.4,-13.1),(-13.1,-12.4)),
    ((-11.0,-10.2),(-11.2,-7.9),(-12.6,-7.0)),
    ((-13.0,-6.3),(-13.8,-5.7),(-14.0,-5.5)),
    ((-12.5,-3.4),(-10.8,-3.5),(-10.1,-2.8)),
    ((-10.6,-.3),(-12.0,1.3),(-13.1,1.5)),
    ((-11.0,3.6),(-8.9,3.4),(-8.0,3.6)),
    ((-8.8,5.6),(-10.0,6.8),(-10.4,7.2)),
    ((-7.5,8.0),(-5.2,7.1),(-4.2,5.7)),
    ((-3.2,2.4),(-2.,-3.0),(8.6,-5.9)))
_FRONT=curve((8.6,-4.9),
    ((11.3,-7.4),(11.6,-10.3),(10.0,-12.7)),
    ((9.0,-10.7),(7.9,-11.0),(6.4,-12.0)),
    ((6.8,-14.3),(4.0,-16.7),(1.8,-17.8)),
    ((2.0,-15.3),(.1,-13.7),(-2.6,-13.9)),
    ((-3.4,-16.5),(-5.7,-17.4),(-7.7,-16.6)),
    ((-6.4,-14.8),(-7.0,-12.0),(-9.0,-11.2)),
    ((-10.0,-12.1),(-11.8,-12.0),(-12.6,-11.5)),
    ((-10.6,-9.5),(-11.4,-7.6),(-12.1,-6.6)),
    ((-13.3,-4.9),(-12.0,-2.9),(-10.2,-2.0)),
    ((-10.0,.0),(-11.5,1.6),(-11.3,3.4)),
    ((-8.3,3.8),(-7.0,1.6),(-6.8,-1.0)),
    ((-2.0,-3.2),(2.9,-4.0),(6.6,-1.6)),
    ((7.8,1.1),(9.3,3.3),(10.2,3.1)),
    ((10.6,1.1),(9.1,-1.0),(8.6,-4.9)))


def strand(d,kit,start,segments,*,sign=1.,width=.82):
    points=curve(start,*segments)
    points=[kit.at(sign*x,y) for x,y in points]
    kit.stroke(d,points,HAIR_MID,width*2.1)
    kit.stroke(d,points,HAIR_GLEAM,width*.65)


def hair_outline(view):
    """Closed hair cut: exterior locks joined to an explicit hairline.

    Pull the tips in a little from the first concept pass. The rounded
    cranium stays underneath, and no skin is used to fill the lock tips.
    The oblique and profile cels share the same swept-back lock order.
    """
    front = view == 'front'
    rear = view.startswith('back')
    frontal = front or view == 'back'
    # The perimeter is sampled from the same cubics as the earlier pass.
    # Only the outside tips are moderated, never the facial attachment.
    def soften(p):
        x,y=p
        x *= .91
        if y < -9.:
            y = -9.+.81*(y+9.)
        elif y > 3.:
            y = 3.+.83*(y-3.)
        return x,y
    if frontal:
        # Outer arc: right temple, crown and left side, then return via
        # the forehead (or the lower nape in the rear view).
        arc=[soften(p) for p in _FRONT[:1+10*8]]
        # The final arc begins at the left temple lock.
        if rear:
            inside=curve((-8.7,3.7),((-7.3,4.3),(-6.2,7.0),(-3.7,7.2)),
                         ((-2.5,7.5),(-.9,6.4),(0.,6.4)),
                         ((2.3,7.9),(4.7,7.8),(6.5,5.7)),
                         ((7.5,4.8),(8.8,4.2),(9.1,3.2)))
        else:
            inside=curve((-8.6,3.1),((-7.9,1.1),(-7.6,-2.2),(-6.8,-3.4)),
                         ((-5.2,-5.6),(-4.3,-6.0),(-3.2,-7.0)),
                         ((-1.5,-6.1),(-.5,-5.7),(1.0,-6.3)),
                         ((3.0,-8.1),(4.9,-7.0),(5.8,-5.7)),
                         ((7.2,-4.3),(7.9,-.4),(8.5,3.0)))
        # Right temple lock joins the start of the outer arc. Do not loop
        # back through the forehead: that would cross the hairline.
        arc += inside + curve(inside[-1], ((9.5,2.8),(9.6,1.2),(9.2,.0)),
                             ((8.7,-1.9),(8.1,-3.3),arc[0]))[1:]
    else:
        arc=[soften(p) for p in _SWEEP[:-8]]
        if rear:
            inside=curve((-4.0,5.7),((-1.6,7.7),(1.0,6.6),(2.8,7.0)),
                         ((5.0,7.2),(7.8,4.8),(8.3,2.0)),
                         ((9.0,-.8),(8.4,-3.6),(8.6,-5.9)))
        else:
            inside=curve((-4.0,5.7),((-5.8,4.2),(-5.0,1.7),(-4.4,-.3)),
                         ((-3.5,-2.9),(-2.3,-4.9),(-1.8,-6.6)),
                         ((.1,-5.5),(1.2,-5.4),(3.0,-6.5)),
                         ((4.4,-7.5),(6.1,-6.3),(7.0,-4.9)),
                         ((7.8,-5.1),(8.4,-5.9),(8.7,-6.3)))
        arc += inside
    sign=-1. if rear else 1.
    return [(sign*x,y) for x,y in arc]


def swept_hair(d,kit,*,front=False,rear=False):
    sign=-1. if rear else 1.
    # Broad dark arcs separate the layered locks; only their leading ridge
    # is highlighted. All three directions share these swept forms.
    if rear:
        marks=[((-8.8,-10.),[((-5.8,-12.9),(-2.2,-13.0),(-.1,-10.7))]),
               ((-7.6,-5.2),[((-4.3,-7.8),(-.7,-6.9),(1.3,-3.0)),((2.4,-.8),(1.1,2.),(.3,4.5))]),
               ((2.3,-12.5),[((5.8,-11.4),(8.7,-8.5),(7.6,-4.8))]),
               ((3.9,-3.9),[((5.0,-1.9),(4.6,.5),(3.9,3.7))])]
    elif front:
        marks=[((-9.3,-7.2),[((-6.3,-10.8),(-4.0,-12.7),(-1.8,-10.3))]),
               ((-3.7,-12.8),[((-.2,-15.0),(3.1,-13.2),(4.2,-10.4))]),
               ((3.0,-10.5),[((5.8,-10.5),(8.0,-9.0),(8.4,-6.8))]),
               ((-8.4,-4.5),[((-10.0,-2.1),(-9.6,-.7),(-9.3,.8))])]
    else:
        marks=[((-10.2,-9.0),[((-6.8,-9.7),(-4.9,-13.4),(-5.8,-15.0))]),
               ((-5.7,-9.0),[((-1.6,-10.6),(2.0,-12.7),(2.3,-15.2))]),
               ((-.9,-7.8),[((3.0,-9.9),(6.0,-9.9),(7.6,-12.1))]),
               ((-10.5,-4.5),[((-7.9,-5.2),(-7.1,-7.7),(-7.2,-8.9))]),
               ((-10.6,1.2),[((-8.9,.2),(-8.2,-1.5),(-7.9,-3.6))])]
    for a,b in marks:strand(d,kit,a,b,sign=sign)


def front_painters(kit):
    head=R.make_front_head(kit,('galwah',),old.SKIN,old.SKIN_DEEP,
        wide=7.8,jaw=5.9,chin=4.,ears=old.SKIN,
        face=lambda d:old._front_nose(d,kit))
    _,eyes,brows,mouth=old.front_painters(kit)
    return head,eyes,brows,mouth


def oblique_painters(kit):
    def cheek(d):
        # Retain the tired eye crease, but soften it to a small cheek plane.
        for x in (1.6,7.):
            kit.line(d,[kit.at(x-1.1,2.35),kit.at(x+.8,2.55)],old.SKIN_SHADE,.4)
    head=R.make_head(kit,('galwah_3q',),old.SKIN,old.SKIN_SHADE,old.SKIN_DEEP,
        skull=(0.,-3.0,7.8,9.5),jaw=(2.4,3.8,5.0,7.0),
        nose=((7.2,-.2),(8.7,2.8),(8.3,3.9),(7.2,4.1)),ear=(-4.8,1.,1.9,2.8),
        over=cheek)
    _,eyes,brows,mouth=old.head_painters(kit)
    return head,eyes,brows,mouth


def side_painters(kit):
    def tired(d):
        kit.line(d,[kit.at(4.8,2.5),kit.at(6.5,2.7)],old.SKIN_SHADE,.4)
    head=R.make_head(kit,('galwah_side',),old.SKIN,old.SKIN_SHADE,old.SKIN_DEEP,
        skull=(0.,-3.0,7.8,9.5),jaw=(2.4,3.8,5.0,7.0),
        nose=((6.8,-.2),(9.4,2.8),(8.8,4.0),(6.8,4.3)),ear=(-3.4,.9,2.1,3.),
        over=tired,far_shade=False)
    eyes=R.make_eyes(kit,(5.8,-.4),None,ink=old.INK,iris=(60,44,40,255),size=1.)
    brows=R.make_brows(kit,[(3.2,-4.),(5.6,-4.4),(8.1,-3.6)],None,old.HAIR,1.3)
    mouth=R.make_mouth(kit,(7.,7.6),(118,54,58,255),wide=.76)
    return head,eyes,brows,mouth


def rear_head(kit, view):
    oblique=view=='back_3q'
    def shape(d):
        kit.oval(d,kit.at(0.,-2.),7.8,9.3,old.WHITE)
        kit.oval(d,kit.at(0.,3.4),6.,7.4,old.WHITE)
        for x in (-1.,1.):
            if not oblique or x==1.:
                kit.oval(d,kit.at(7.7*x,1.),1.9,2.9,old.WHITE)
    def paint(d):
        for x in (-1.,1.):
            if not oblique or x==1.:
                kit.oval(d,kit.at(7.8*x,1.),1.5,2.5,old.SKIN,old.OUTLINE,.6)
                kit.line(d,[kit.at(7.7*x,-.3),kit.at(8.2*x,1.)],old.SKIN_DEEP,.5)
    return kit.solid(('galwah_rear',view),shape,old.SKIN,paint,outline=1.3,rim=.3,
                     shade=.35,shade_colour=old.SKIN_DEEP)


def hair_art(kit, view):
    """Paint hair in its own color, with its own silhouette and lighting."""
    front=view=='front'; rear=view.startswith('back')
    def shape(d):
        kit.poly(d,[kit.at(*p) for p in hair_outline(view)],old.WHITE)
    hair=kit.solid(('galwah_hair',view),shape,old.HAIR,
                   lambda d:swept_hair(d,kit,front=front,rear=rear),
                   outline=1.12,rim=.12,shade=.16,shade_colour=(34,25,31,255))
    # Ears sit over the temple/nape locks, not inside a skin-colored
    # silhouette expanded to include the hair. Their positions are the
    # same as the corresponding bald cel.
    def ears(d):
        if front or view=='back':
            for x in (-7.8,7.8):
                kit.oval(d,kit.at(x,.8),1.5,2.5,old.SKIN,old.OUTLINE,.6)
        elif view=='back_3q':
            kit.oval(d,kit.at(7.8,1.),1.5,2.5,old.SKIN,old.OUTLINE,.6)
            kit.line(d,[kit.at(7.7,-.3),kit.at(8.2,1.)],old.SKIN_DEEP,.5)
        else:
            x,y,rx,ry=(-4.8,1.,1.9,2.8) if view=='front_3q' else (-3.4,.9,2.1,3.)
            kit.oval(d,kit.at(x,y),rx,ry,old.SKIN,old.OUTLINE,.6)
            kit.line(d,[kit.at(x-.5,y-1.4),kit.at(x+.5,y),kit.at(x-.3,y+1.4)],old.SKIN_DEEP,.45)
    return hair+kit.piece(('galwah_hair_ears',view),ears)


def head_parts(ctx, parts, joints):
    view=ctx.view.key
    kit=VectorKit(f'galwah-{view}-legacy')
    scale=ctx.fig.hh/25.4*ctx.cv.unit
    x,y=ctx.cv.xy(joints['neck'])
    flip=-1 if ctx.view.mirrored and view in ('front','back') else 1
    anchor=.6 if view in ('front_3q','side') else 0.
    tf=f'translate({x:.6f} {y:.6f}) scale({scale*flip:.8f} {scale:.8f}) translate({anchor} -9.7)'
    out=[p for p in parts if p.bone!='head' or p.name=='neck_upper']
    def add(name,z,xml,channel=None,default=None):
        if xml:
            out.append(Part(name,'head',z,[SvgFragment(xml,tf)],name.replace('_',' '),channel,default))
    if view.startswith('back'):
        add('head',50,rear_head(kit,view))
        add('head_hair',50.1,hair_art(kit,view))
        return out
    if view=='front':
        painters=front_painters(kit); centers=((-3.4,-.6),(3.4,-.6))
    elif view=='front_3q':
        painters=oblique_painters(kit); centers=((1.6,-.4),(7.,-.6))
    else:
        painters=side_painters(kit); centers=((5.8,-.4),)
    head,eyes,brows,mouth=painters
    add('head',50,head())
    add('head_hair',50.1,hair_art(kit,view))
    expressions=face.expression_palette(ctx.fig.spec.face.expression_profile)
    for name,e in expressions.items():
        eye_mode=('closed' if e.lid>.75 or e.squint>.65 else 'wide' if e.lid<-.32 else
                  'up' if e.gaze[1]>.2 else 'open')
        mood=1 if e.brow_raise>.45 else -1 if e.brow_inner<-.35 or e.brow_raise<-.35 else 0
        en,bn=face.eyes_part(name),face.brows_part(name)
        add(en,54.2,eyes(eye_mode),en+'_vis',int(name=='neutral'))
        add(bn,54.3,brows(mood),bn+'_vis',int(name=='neutral'))
    for name in face.TALKING:
        for vis in face.VISEMES:
            e=face.with_viseme(expressions[name],vis)
            mode=('smile' if e.smile>.4 else 'flat') if e.open<.17 else ('o' if e.round>.45 else
                     'grit' if e.teeth>.6 else 'big' if e.open>.65 else 'open')
            mn=face.mouth_part(name,vis)
            add(mn,54.6,mouth(mode),mn+'_vis',int((name,vis)==('neutral','rest')))
    # The eye drawings are separate opacity channels. The blink covers the
    # open marks before drawing the original closed lids; it leaves brows alone.
    def cover(d):
        for c in centers:
            kit.oval(d,kit.at(*c),2.45,2.35,old.SKIN)
    add('face_blink',55.9,kit.piece(('blink_cover',),cover)+eyes('closed'),'face_blink_vis',0)
    return out
