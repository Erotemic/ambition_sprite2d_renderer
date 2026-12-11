"""Original Neil face painters, with directional native face channels."""
from functools import partial
from ...chargen import face
from ...chargen.drawkit import Part
from ...chargen.legacy_vector import VectorKit
from ...chargen.svgout import SvgFragment
from ...targets.characters import neil_ongras_turfson as old
from ...targets.characters import _person_rig as R


def oblique_painters(k):
    head=R.make_head(k,('neil',),old.SKIN,old.SKIN_SHADE,old.SKIN_DEEP,
        skull=(0.,-2.2,8.8,9.),jaw=(2.2,4.4,7.,7.6),
        nose=((7.4,-.6),(10.6,2.8),(10.2,4.6),(7.2,5.)),ear=(-5.4,1.2,2.3,3.2),
        shape=partial(old._hair_shape,K=k),under=partial(old._hair,K=k),over=partial(old._face,K=k))
    eyes=R.make_eyes(k,old.NEAR_EYE,old.FAR_EYE,ink=old.INK,iris=(70,40,28,255),size=1.05)
    brows=R.make_brows(k,[(-1.6,-3.8),(1.,-4.8),(3.6,-4.2)],
        [(5.4,-4.4),(7.2,-5.),(8.8,-4.2)],old.HAIR,1.4)
    mouth=R.make_mouth(k,(5.6,8.6),(98,40,44,255),wide=1.1)
    return head,eyes,brows,mouth


def side_painters(k):
    # Profile from the existing round-look recipe: one eye, broader nose,
    # the short haircut and the moustache, never a chin beard.
    def shape(d):
        k.oval(d,k.at(-1.4,-5.6),10.6,8.8,old.WHITE)
    def hair(d):
        k.poly(d,[k.at(*p) for p in ((20.,-8.6),(10.2,-8.6),(7.8,-7.6),(3.8,-8.2),
            (1.6,-6.4),(1.,-3.),(1.4,1.6),(-.6,1.8),(-3.8,3.6),(-4.4,7.),
            (-20.,7.),(-20.,-26.),(20.,-26.))],old.HAIR)
        for x,y in ((-5.6,-9.6),(-1.4,-12.),(3.6,-12.),(-8.2,-5.),(7.8,-10.4),(1.2,-9.6),(-9.,-.4),(-6.4,3.4)):
            k.oval(d,k.at(x,y),.8,.6,old.HAIR_LIGHT)
    def detail(d):
        k.poly(d,[k.at(*p) for p in ((4.4,5.6),(7.4,4.6),(10.6,5.2),
            (11.2,7.),(7.8,6.8),(4.2,7.4))],old.HAIR)
        k.line(d,[k.at(2.4,3.6),k.at(3.2,5.6)],old.mix(old.SKIN,old.SKIN_DEEP,.5),.5)
    head=R.make_head(k,('neil_side',),old.SKIN,old.SKIN_SHADE,old.SKIN_DEEP,
        skull=(0.,-2.2,9.6,9.),jaw=(3.,4.4,7.4,7.6),
        nose=((8.2,-.6),(11.4,2.8),(11.,4.6),(8.,5.)),ear=(-1.6,1.2,2.3,3.2),
        shape=shape,under=hair,over=detail,far_shade=False)
    eyes=R.make_eyes(k,(6.6,-.4),None,ink=old.INK,iris=(70,40,28,255),size=1.05)
    brows=R.make_brows(k,[(4.4,-4.2),(6.6,-5.),(8.8,-4.2)],None,old.HAIR,1.4)
    mouth=R.make_mouth(k,(8.4,8.6),(98,40,44,255),wide=.6)
    return head,eyes,brows,mouth


def rear_head(k,view):
    def shape(d):
        k.oval(d,k.at(0.,-1.6),9.,9.4,old.WHITE)
        k.oval(d,k.at(0.,3.6),7.6,7.8,old.WHITE)
        k.oval(d,k.at(0.,-5.4),10.2,8.6,old.WHITE)
        for sign in (-1.,1.):
            if view=='back' or sign==1.:
                k.oval(d,k.at(9.*sign,.8),2.,3.,old.WHITE)
    def paint(d):
        k.poly(d,[k.at(*p) for p in ((-20.,-26.),(20.,-26.),(20.,4.),(9.,4.),
            (6.,7.),(3.,8.2),(-3.,8.2),(-6.,7.),(-9.,4.),(-20.,4.))],old.HAIR)
        for x,y in ((-6.,-10.),(-2.,-12.4),(3.,-12.2),(7.,-9.4),(.6,-10.),(-8.6,-5.),(8.8,-5.4),(-3.,3.),(3.,4.)):
            k.oval(d,k.at(x,y),.8,.6,old.HAIR_LIGHT)
        for sign in (-1.,1.):
            if view=='back' or sign==1.:
                k.oval(d,k.at(9.*sign,.8),1.5,2.5,old.SKIN,old.OUTLINE,.6)
    return k.solid(('neil_rear',view),shape,old.SKIN,paint,outline=1.3,rim=.3,
                   shade=.35,shade_colour=old.SKIN_DEEP)


def head_parts(ctx,parts,joints):
    view=ctx.view.key; k=VectorKit(f'neil-{view}-legacy')
    scale=ctx.fig.hh/25.4*ctx.cv.unit
    x,y=ctx.cv.xy(joints['neck'])
    flip=-1 if ctx.view.mirrored and view in ('front','back') else 1
    anchor=-.5 if view in ('front_3q','side') else 0.
    tf=f'translate({x:.6f} {y:.6f}) scale({scale*flip:.8f} {scale:.8f}) translate({anchor} -11.6)'
    out=[p for p in parts if p.bone!='head' or p.name=='neck_upper']
    def add(name,z,xml,channel=None,default=None):
        if xml:out.append(Part(name,'head',z,[SvgFragment(xml,tf)],name.replace('_',' '),channel,default))
    if view.startswith('back'):
        add('head',50,rear_head(k,view)); return out
    if view=='front':
        painters=(partial(old._front_head,K=k),partial(old._front_eyes,K=k),
                  partial(old._front_brows,K=k),partial(old._front_mouth,K=k))
        centers=((-3.6,-.8),(3.6,-.8))
    elif view=='front_3q':
        painters=oblique_painters(k); centers=(old.NEAR_EYE,old.FAR_EYE)
    else:
        painters=side_painters(k); centers=((6.6,-.4),)
    head,eyes,brows,mouth=painters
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
            mode=('smile' if e.smile>.4 else 'flat') if e.open<.17 else ('big' if e.open>.65 else 'open')
            mn=face.mouth_part(name,vis)
            add(mn,54.6,mouth(mode),mn+'_vis',int((name,vis)==('neutral','rest')))
    def cover(d):
        for c in centers:k.oval(d,k.at(*c),2.6,2.5,old.SKIN)
    add('face_blink',55.9,k.piece(('blink_cover',),cover)+eyes('closed'),'face_blink_vis',0)
    return out
