"""Galwah's original facial painters and matching directional head cels."""
from __future__ import annotations

from ...chargen import face
from ...chargen.drawkit import Part
from ...chargen.legacy_vector import VectorKit
from ...chargen.svgout import SvgFragment
from ...targets.characters import galwah as old
from ...targets.characters import _person_rig as R


# The three-quarter legacy cel is the design authority. Its angular crown
# has a swept-back left tip, two tall central locks and a shorter right tip.
# The frontal drawing exposes the same locks across the forehead; the rear
# reverses their left/right order rather than inventing a rounded hairstyle.
_CROWN = ((-9.5,-8.),(-11.2,-12.1),(-6.9,-11.6),(-5.2,-16.),
          (-1.8,-12.8),(1.8,-16.6),(4.7,-12.9),(8.1,-14.7),
          (10.1,-9.),(8.2,-5.),(-8.8,-5.))
_SIDE_LOCKS = (
    ((-8.7,-5.5),(-10.8,-1.5),(-8.6,.3),(-10.,3.8),(-6.6,2.3),(-6.8,-4.)),
    ((8.3,-6.),(10.6,-3.5),(8.8,-.7),(9.8,2.9),(6.7,1.8),(6.4,-4.)),
)


def angular_crown(d, kit, *, rear=False):
    """The same angular crown and temple locks, viewed from either end."""
    sign = -1. if rear else 1.
    kit.oval(d, kit.at(0.,-5.8),9.5,8.3,old.WHITE)
    for points in (_CROWN,*_SIDE_LOCKS):
        kit.poly(d,[kit.at(sign*x,y) for x,y in points],old.WHITE)


def front_painters(kit):
    # Keep the original frontal skull, ears, nose and facial channels.
    # Only the hair silhouette, hairline and strands change.
    def hair(d):
        kit.poly(d,[kit.at(x,y) for x,y in ((-20.,-26.),(20.,-26.),(20.,4.),
            (7.6,4.),(7.0,-3.4),(5.8,-5.7),(3.6,-7.6),(1.,-5.9),
            (-2.4,-8.2),(-5.8,-5.7),(-7.1,-3.6),(-7.6,4.),(-20.,4.))],old.HAIR)
        for line in (((-8.7,-7.),(-5.2,-12.),(-2.,-10.7)),
                     ((-2.,-10.7),(1.7,-13.8),(5.8,-10.)),
                     ((3.4,-7.),(5.8,-10.)),((-8.1,-4.),(-9.1,-.9)),
                     ((8.1,-5.),(8.8,-1.7))):
            kit.line(d,[kit.at(*q) for q in line],old.HAIR_LIGHT,.6)
    head=R.make_front_head(kit,('galwah',),old.SKIN,old.SKIN_DEEP,
        wide=7.8,jaw=6.,chin=4.,ears=old.SKIN,
        shape=lambda d:angular_crown(d,kit),hair=hair,
        face=lambda d:old._front_nose(d,kit))
    _,eyes,brows,mouth=old.front_painters(kit)
    return head,eyes,brows,mouth


def side_painters(kit):
    def hair(d):
        kit.poly(d,[kit.at(x,y) for x,y in ((-20.,-26.),(20.,-26.),(20.,-7.),
            (6.8,-7.),(4.5,-5.),(1.,-7.5),(-2.,-3.),(-4.8,-1.),(-6.,4.),
            (-4.8,7.),(-20.,7.))],old.HAIR)
        for line in (((-7.,-7.),(-4.,-11.),(1.,-12.)),((-8.,-1.),(-5.,-5.),(-2.,-6.)),
                     ((2.,-10.),(5.,-8.5))):
            kit.line(d,[kit.at(*p) for p in line],old.HAIR_LIGHT,.6)
    def tired(d):
        kit.line(d,[kit.at(4.5,2.4),kit.at(7.1,2.7)],old.SKIN_DEEP,.55)
    head=R.make_head(kit,('galwah_side',),old.SKIN,old.SKIN_SHADE,old.SKIN_DEEP,
        skull=(0.,-2.4,7.8,8.8),jaw=(2.4,3.8,5.0,7.0),
        nose=((6.8,-.2),(10.4,3.),(9.4,4.4),(6.8,4.6)),ear=(-3.4,.9,2.1,3.),
        shape=lambda d:old._hair_shape(d,kit),under=hair,over=tired,far_shade=False)
    eyes=R.make_eyes(kit,(5.8,-.4),None,ink=old.INK,iris=(60,44,40,255),size=1.)
    brows=R.make_brows(kit,[(3.2,-4.),(5.6,-4.4),(8.1,-3.6)],None,old.HAIR,1.3)
    mouth=R.make_mouth(kit,(7.,7.6),(118,54,58,255),wide=.76)
    return head,eyes,brows,mouth


def rear_head(kit, view):
    """A rounded skull, uncovered nape and the reflected angular crown."""
    oblique=view=='back_3q'
    def shape(d):
        kit.oval(d,kit.at(0.,-2.),7.8,9.3,old.WHITE)
        kit.oval(d,kit.at(0.,3.4),6.,7.4,old.WHITE)
        angular_crown(d,kit,rear=True)
        for x in (-1.,1.):
            if not oblique or x==1.:
                kit.oval(d,kit.at(7.7*x,1.),1.9,2.9,old.WHITE)
    def paint(d):
        kit.poly(d,[kit.at(x,y) for x,y in ((-20.,-26.),(20.,-26.),(20.,3.2),
            (7.5,3.2),(5.1,6.6),(2.4,8.),(-.7,6.5),(-3.8,8.2),(-6.2,5.),
            (-8.,3.4),(-20.,3.4))],old.HAIR)
        for line in (((-7.,-8.),(-4.,-12.),(-1.,-12.8)),((-3.8,-8.8),(-.6,-5.8),(-2.,1.)),
                     ((1.3,-12.),(5.8,-9.),(7.,-5.)),((4.4,-4.5),(2.4,.5),(3.,4.2))):
            kit.line(d,[kit.at(*p) for p in line],old.HAIR_LIGHT,.62)
        for x in (-1.,1.):
            if not oblique or x==1.:
                kit.oval(d,kit.at(7.8*x,1.),1.5,2.5,old.SKIN,old.OUTLINE,.6)
                kit.line(d,[kit.at(7.7*x,-.3),kit.at(8.2*x,1.)],old.SKIN_DEEP,.5)
    return kit.solid(('galwah_rear',view),shape,old.SKIN,paint,outline=1.3,rim=.3,
                     shade=.35,shade_colour=old.SKIN_DEEP)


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
        return out
    if view=='front':
        painters=front_painters(kit); centers=((-3.4,-.6),(3.4,-.6))
    elif view=='front_3q':
        painters=old.head_painters(kit); centers=((1.6,-.4),(7.,-.6))
    else:
        painters=side_painters(kit); centers=((5.8,-.4),)
    head,eyes,brows,mouth=painters
    add('head',50,head())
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
