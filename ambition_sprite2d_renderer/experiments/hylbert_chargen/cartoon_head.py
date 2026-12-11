"""Davy Hylbert's original front/oblique painters, with native face channels."""
from __future__ import annotations
from functools import partial
from ...chargen import face
from ...chargen.drawkit import Part
from ...chargen.legacy_vector import VectorKit
from ...chargen.svgout import SvgFragment
from ...targets.characters import davy_hylbert as old
from ...targets.characters import _person_rig as R


def front_painters(k, *, bare=False):
    def bare_shape(d):
        k.poly(d,[(-6.6,4.),(6.6,4.),(5.4,12.),(0.,16.),(-5.4,12.)],old.WHITE)
        for sign in (-1.,1.):
            k.oval(d,(sign*7.1,-.7),1.65,4.6,old.WHITE)
    def bare_hair(d):
        for sign in (-1.,1.):
            k.poly(d,[(sign*5.4,-8.6),(sign*9.4,-7.),(sign*9.4,3.),
                      (sign*6.6,3.),(sign*6.2,-4.)],old.BEARD)
            k.line(d,[(sign*7.3,-5.),(sign*7.3,.6)],old.BEARD_DARK,.55)

    head=R.make_front_head(k,('hylbert',),old.SKIN,old.SKIN_DEEP,wide=7.8,jaw=6.4,
        chin=3.8,ears=old.SKIN,shape=bare_shape if bare else partial(old._front_hat_shape,K=k),
        hair=bare_hair if bare else partial(old._front_hat,K=k),face=partial(old._front_beard,K=k,animated=True))
    eyes=R.make_front_eyes(k,('hylbert',),white=None,ink=old.INK,spread=3.4,y=-.6,size=.9)
    brows=R.make_front_brows(k,('hylbert',),old.BEARD_DARK,spread=3.4,y=-4.4)
    mouth=R.make_front_mouth(k,('hylbert',),y=8.9,colour=(150,90,90,255),wide=.75)
    return head,eyes,brows,mouth


def oblique_painters(k):
    head=R.make_head(k,('hylbert',),old.SKIN,old.SKIN_SHADE,old.SKIN_DEEP,
        skull=(0.,-2.4,7.8,8.8),jaw=(2.6,4.,5.4,7.2),
        nose=((7.2,-.8),(10.2,3.),(9.6,4.6),(7.2,5.)),ear=(-5.,1.,2.,3.),
        shape=partial(old._shape,K=k),under=partial(old._under,K=k),
        over=partial(old._over,K=k,animated=True))
    eyes=R.make_eyes(k,(1.8,-.2),(7.1,-.4),ink=old.INK,white=None,lid=old.SKIN_DEEP,size=.9)
    brows=R.make_brows(k,[(-1.2,-4.2),(1.6,-5.),(4.4,-4.4)],
        [(5.8,-4.6),(7.2,-5.),(8.6,-4.4)],old.BEARD,1.2,under=old.BEARD_DARK)
    mouth=R.make_mouth(k,(5.6,8.9),(140,80,84,255),wide=.80)
    return head,eyes,brows,mouth


def profile_painters(k):
    beard_points=((.5,4.8),(5.,6.2),(10.,5.2),(10.,9.),(7.2,13.),(5.6,16.8),(2.6,13.),(.5,7.5))
    def shape(d):
        k.poly(d,[k.at(*p) for p in beard_points],old.WHITE)
        k.oval(d,k.at(-6.,.5),3.2,5.4,old.WHITE)
    def under(d):
        k.poly(d,[k.at(*p) for p in ((-20.,-20.),(-3.4,-20.),(-3.4,-2.),
            (-5.,3.8),(-4.4,6.),(-20.,6.))],old.BEARD)
        k.line(d,[k.at(-6.,-4.),k.at(-8.,-.6),k.at(-6.6,4.)],old.BEARD_DARK,.6)
    def beard(d):
        k.poly(d,[k.at(*p) for p in beard_points],old.BEARD)
        k.poly(d,[k.at(*p) for p in ((3.2,5.2),(7.8,4.6),(10.6,5.9),
            (10.,7.),(6.4,6.8),(3.,7.6))],old.BEARD)
        k.line(d,[k.at(3.,7.6),k.at(6.4,6.8),k.at(10.,7.)],old.BEARD_DARK,.55)
        k.line(d,[k.at(4.,10.),k.at(5.4,14.5)],old.BEARD_DARK,.5)
        k.oval(d,k.at(5.6,-.4),2.8,2.9,old.LENS)
    head=R.make_head(k,('hylbert_profile',),old.SKIN,old.SKIN_SHADE,old.SKIN_DEEP,
        skull=(0.,-2.4,7.8,8.8),jaw=(2.6,4.,5.4,7.2),
        nose=((7.2,-.8),(10.5,3.),(9.4,4.5),(7.2,5.)),ear=(-4.,1.,2.,3.),
        shape=shape,under=under,over=beard,far_shade=False)
    eyes=R.make_eyes(k,(5.6,-.4),None,white=None,ink=old.INK,lid=old.SKIN_DEEP,size=.9)
    brows=R.make_brows(k,[(3.,-4.2),(5.6,-5.),(8.2,-4.4)],None,old.BEARD,1.2,under=old.BEARD_DARK)
    mouth=R.make_mouth(k,(7.5,8.9),(140,80,84,255),wide=.6)
    def glasses(d):
        k.oval(d,k.at(5.6,-.4),2.8,2.9,None,old.FRAME,.7)
        k.line(d,[k.at(2.8,-.6),k.at(-4.,-.4)],old.FRAME,.6)
    return head,eyes,brows,mouth,lambda:k.piece(('profile_glasses',),glasses)


def rear_head(k,view):
    def shape(d):
        k.oval(d,k.at(0.,-2.2),7.9,9.4,old.WHITE)
        k.oval(d,k.at(0.,3.5),6.1,7.0,old.WHITE)
        for sign in (-1.,1.):
            if view=='back' or sign==1.:
                k.oval(d,k.at(sign*7.8,1.),1.9,2.9,old.WHITE)
    def hair(d):
        k.poly(d,[k.at(*p) for p in ((-20.,-25.),(20.,-25.),(20.,5.4),
            (7.,5.4),(4.8,7.),(0.,7.9),(-5.,7.),(-7.2,5.),(-20.,5.))],old.BEARD)
        for x in (-5.,-2.,2.,5.):
            k.line(d,[k.at(x,-4.),k.at(x*.9,3.),k.at(x*.75,6.5)],old.BEARD_DARK,.55)
        for sign in (-1.,1.):
            if view=='back' or sign==1.:
                k.oval(d,k.at(sign*7.8,1.),1.5,2.5,old.SKIN,old.OUTLINE,.6)
                if view=='back_3q':
                    k.line(d,[k.at(8.4,-.5),k.at(6.8,-.4)],old.FRAME,.6)
    return k.solid(('hylbert_rear',view),shape,old.SKIN,hair,outline=1.3,rim=.3,
                   shade=.35,shade_colour=old.SKIN_DEEP)


def rear_hat(k,view):
    def shape(d):
        k.rrect(d,-8.2,-17.,8.2,-7.4,2.4,old.WHITE)
        k.oval(d,k.at(0.,-7.2),13.2 if view=='back' else 13.8,2.6,old.WHITE)
    def detail(d):
        k.poly(d,[k.at(-9.,-11.5),k.at(9.,-11.5),k.at(9.,-8.2),k.at(-9.,-8.2)],old.BAND)
        k.line(d,[k.at(-12.3,-6.6),k.at(0.,-5.6),k.at(12.3,-6.6)],old.HAT_DARK,.7)
    return k.solid(('rear_hat',view),shape,old.HAT,detail,outline=1.2,rim=.3,
                   shade=.35,shade_colour=old.HAT_DARK)


def head_parts(ctx,parts,joints):
    view=ctx.view.key; k=VectorKit(f'hylbert-{view}-legacy')
    scale=ctx.fig.hh/25.4*ctx.cv.unit
    x,y=ctx.cv.xy(joints['neck'])
    flip=-1 if ctx.view.mirrored and view in ('front','back') else 1
    anchor=.35 if view in ('front_3q','side') else 0.
    tf=f'translate({x:.6f} {y:.6f}) scale({scale*flip:.8f} {scale:.8f}) translate({anchor} -13.3)'
    out=[p for p in parts if p.bone!='head' or p.name=='neck_upper']
    def add(name,z,xml,channel=None,default=None):
        if xml:out.append(Part(name,'head',z,[SvgFragment(xml,tf)],name.replace('_',' '),channel,default))
    if view.startswith('back'):
        add('head',50,rear_head(k,view)); add('summer_hat',56,rear_hat(k,view),'hat_worn_vis',1)
        return out
    if view=='front':
        head,eyes,brows,mouth=front_painters(k); centers=((-3.4,-.6),(3.4,-.6)); glasses=None
    elif view=='front_3q':
        head,eyes,brows,mouth=oblique_painters(k); centers=((1.8,-.2),(7.1,-.4))
        glasses=lambda:old._glasses(k)
    else:
        head,eyes,brows,mouth,glasses=profile_painters(k); centers=((5.6,-.4),)
    if view=='front':
        add('head',50,head(),'hat_worn_vis',1)
        bare_head=front_painters(k,bare=True)[0]
        add('bare_head',50,bare_head(),'ability_hat_held_vis',0)
    else:
        add('head',50,head())
    expressions=face.expression_palette(ctx.fig.spec.face.expression_profile)
    for name,e in expressions.items():
        mode=('closed' if e.lid>.75 or e.squint>.65 else 'wide' if e.lid<-.32 else
              'up' if e.gaze[1]>.2 else 'open')
        mood=1 if e.brow_raise>.45 else -1 if e.brow_inner<-.35 or e.brow_raise<-.35 else 0
        en,bn=face.eyes_part(name),face.brows_part(name)
        add(en,54.2,eyes(mode),en+'_vis',int(name=='neutral'))
        add(bn,54.3,brows(mood),bn+'_vis',int(name=='neutral'))
    for name in face.TALKING:
        for vis in face.VISEMES:
            e=face.with_viseme(expressions[name],vis)
            mode=('smile' if e.smile>.4 else 'flat') if e.open<.17 else ('o' if e.round>.45 else
                  'grit' if e.teeth>.6 else 'big' if e.open>.65 else 'open')
            mn=face.mouth_part(name,vis)
            add(mn,54.6,mouth(mode),mn+'_vis',int((name,vis)==('neutral','rest')))
    def cover(d):
        # Cover the pupil but preserve the rim of the spectacles.
        for cx,cy in centers:
            k.oval(d,k.at(cx,cy),1.55,1.65,old.SKIN)
            k.oval(d,k.at(cx,cy),1.55,1.65,old.LENS)
    add('face_blink',55.,k.piece(('blink_cover',),cover)+eyes('closed'),'face_blink_vis',0)
    if glasses is not None:add('wire_glasses',55.4,glasses())
    if view!='front':add('summer_hat',56.,old._hat(k),'hat_worn_vis',1)
    return out
