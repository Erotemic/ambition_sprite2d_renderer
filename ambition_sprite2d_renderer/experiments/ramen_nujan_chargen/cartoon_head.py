"""Ramen-nujan's own face, drawn as vectors with native expression channels.

It is the face of his original drawing (``targets/characters/ramen_nujan.py``
for the three-quarter view, his round preview for the front and the profile):
short black hair parted and combed across, heavy brows, eyes with a heavy lid,
a nose that is one line. The light on it is soft, and his hair has a sheen
that follows the comb. The rear views are drawn here.
"""
from __future__ import annotations
from ...chargen import face
from ...chargen.drawkit import Part
from ...chargen.legacy_vector import VectorKit
from ...chargen.svgout import SvgFragment
from ...targets.characters import ramen_nujan as old
from ...targets.characters import _person_rig as R
from ...targets.characters._ai_era_kit import mix

#: His head against his original drawing, which stands 108 units high.
SIZE=1.06
JAW_LINE=mix(old.SKIN,old.SKIN_DEEP,.55)
SHEEN=mix(old.HAIR,old.HAIR_LIGHT,.62)


class FaceKit(VectorKit):
    """The vector kit, with a softer light than the raster kit gives a head."""

    def solid(self,key,shape,fill,detail=None,*,rim=.3,shade=.35,light=(3.,-4.),dark=(-4.,5.5),outline=1.3,**kw):
        return super().solid(key,shape,fill,detail,rim=rim*.38,shade=shade*.62,light=(2.,-2.6),dark=(-3.2,4.2),
                             outline=outline*.88,**kw)


def _lock(k,d,points,width=1.):
    """A tapered sheen along the comb of his hair."""
    left,right=[],[]
    n=len(points)-1
    for i,(x,y) in enumerate(points):
        w=width*(1.-abs(2.*i/n-1.)**1.6)*.5
        left.append((x,y-w)); right.append((x,y+w))
    k.poly(d,left+right[::-1],SHEEN)


def front_painters(k):
    def shape(d):
        k.oval(d,(0.,-4.8),9.6,7.6,old.WHITE)
    def hair(d):
        k.poly(d,[(-20.,-26.),(20.,-26.),(20.,6.),(9.6,6.),(8.8,1.),(8.2,-4.6),(5.8,-7.4),(1.6,-8.4),
                  (-2.6,-8.2),(-5.8,-6.8),(-8.2,-4.4),(-8.8,1.),(-9.6,6.),(-20.,6.)],old.HAIR)
        k.line(d,[(-3.8,-12.6),(-3.2,-8.6)],SHEEN,.6)
        _lock(k,d,[(-2.6,-11.),(0.,-11.8),(3.2,-11.6),(6.2,-10.2),(8.,-7.6)],1.3)
        _lock(k,d,[(-1.4,-9.4),(1.6,-10.),(4.6,-9.2),(6.6,-7.6)],.8)
        _lock(k,d,[(-5.4,-10.6),(-7.4,-8.4),(-8.6,-5.4)],.9)
    def nose(d):
        k.line(d,[(-.4,-.4),(-1.,2.8),(0.,3.6),(1.,2.8)],old.SKIN_DEEP,.7)
    return (R.make_front_head(k,('ramen',),old.SKIN,old.SKIN_DEEP,wide=8.6,jaw=7.4,chin=3.4,ears=old.SKIN,
                              shape=shape,hair=hair,face=nose),
            R.make_front_eyes(k,('ramen',),spread=3.6,y=-.2,ink=old.INK,white=old.EYE_WHITE,iris=old.IRIS),
            R.make_front_brows(k,('ramen',),old.HAIR,spread=3.6,y=-3.8,width=1.3),
            R.make_front_mouth(k,('ramen',),y=7.,colour=old.MOUTH,wide=.7))


def oblique_painters(k):
    return (lambda:old._head(K=k),lambda mode:old._eyes(mode,K=k),
            lambda mood:old._brows(mood,K=k),lambda mode:old._mouth(mode,K=k))


def profile_painters(k):
    def shape(d):
        k.oval(d,(-1.4,-4.4),9.6,8.2,old.WHITE)
        k.oval(d,(-4.2,1.6),5.4,6.2,old.WHITE)
    def hair(d):
        k.poly(d,[(20.,-26.),(20.,-7.2),(8.4,-7.2),(6.2,-8.8),(3.,-8.2),(1.8,-4.8),(1.6,.6),(-.6,1.2),(-1.4,4.4),
                  (-3.6,6.6),(-5.6,8.4),(-20.,8.4),(-20.,-26.)],old.HAIR)
        _lock(k,d,[(-7.,-9.6),(-3.4,-11.6),(.8,-12.),(4.6,-11.2),(7.4,-9.2)],1.3)
        _lock(k,d,[(-4.6,-8.8),(-1.,-9.8),(2.4,-9.6)],.8)
        _lock(k,d,[(-8.6,-5.4),(-9.2,-2.),(-8.8,1.6)],.8)
    def jaw(d):
        k.line(d,[(.4,8.6),(3.6,10.8),(6.4,10.4)],JAW_LINE,.6)
    return (R.make_head(k,('ramen_side',),old.SKIN,old.SKIN_SHADE,old.SKIN_DEEP,skull=(0.,-1.4,8.8,9.8),
                        jaw=(3.,3.6,6.2,7.8),nose=((7.8,-1.),(9.9,2.6),(9.4,3.6),(7.8,4.)),
                        ear=(-1.4,1.6,2.2,3.),shape=shape,under=hair,over=jaw,far_shade=False),
            R.make_eyes(k,(5.8,0.),None,ink=old.INK,white=old.EYE_WHITE,iris=old.IRIS,lid=old.INK,size=.95),
            R.make_brows(k,[(4.,-3.4),(6.,-4.1),(8.,-3.6)],None,old.HAIR,1.3),
            R.make_mouth(k,(7.2,6.8),old.MOUTH,wide=.55))


def rear_head(k,view):
    """Short black hair to the nape."""
    ears=(-1.,1.) if view=='back' else (1.,)
    def shape(d):
        k.oval(d,(0.,-3.6),9.6,8.8,old.WHITE)
        k.oval(d,(0.,3.2),7.4,7.4,old.WHITE)
        for sign in ears:
            k.oval(d,(sign*8.8,1.2),2.,3.,old.WHITE)
    def hair(d):
        k.poly(d,[(-20.,-26.),(20.,-26.),(20.,1.),(8.2,3.),(6.6,7.2),(0.,8.4),(-6.6,7.2),(-8.2,3.),(-20.,1.)],old.HAIR)
        _lock(k,d,[(5.6,-9.8),(1.6,-11.4),(-3.4,-11.),(-7.2,-7.6)],1.2)
        _lock(k,d,[(6.6,-6.),(3.,-7.6),(-1.4,-7.4),(-4.6,-5.4)],.8)
        for sign in ears:
            k.oval(d,(sign*8.8,1.2),1.5,2.5,old.SKIN,old.OUTLINE,.6)
    return k.solid(('ramen_rear',view),shape,old.SKIN,hair,shade_colour=old.SKIN_DEEP)


def eye_mode(name,e):
    if name=='pained':
        return 'wince'
    return ('happy' if e.squint>.65 else 'closed' if e.lid>.75 else 'wide' if e.lid<-.32 else
            'up' if e.gaze[1]>.2 else 'open')


def mouth_mode(e):
    if e.open<.17:
        return 'smile' if e.smile>.25 else 'flat'
    return 'o' if e.round>.45 else 'grit' if e.teeth>.6 else 'big' if e.open>.65 else 'open'


def head_parts(ctx,parts,joints):
    view=ctx.view.key; k=FaceKit(f'ramen-{view}-head',ink=old.OUTLINE)
    scale=SIZE*ctx.fig.H/108.*ctx.cv.unit
    x,y=ctx.cv.xy(joints['neck'])
    flip=-1 if ctx.view.mirrored and view in ('front','back') else 1
    # The middle of his head from the base of his neck.
    tf=f'translate({x:.6f} {y:.6f}) scale({scale*flip:.8f} {scale:.8f}) translate({.6 if view in ("front_3q","side") else 0.} -10.8)'
    out=[p for p in parts if p.bone!='head' or p.name=='neck_upper']
    def add(name,z,xml,channel=None,default=None):
        if xml:out.append(Part(name,'head',z,[SvgFragment(xml,tf)],name.replace('_',' '),channel,default))
    if view.startswith('back'):
        add('head',50,rear_head(k,view))
        return out
    head,eyes,brows,mouth={'front':front_painters,'front_3q':oblique_painters}.get(view,profile_painters)(k)
    centers={'front':((-3.6,-.2),(3.6,-.2)),'front_3q':(old.NEAR_EYE,old.FAR_EYE)}.get(view,((5.8,0.),))
    add('head',50,head())
    expressions=face.expression_palette(ctx.fig.spec.face.expression_profile)
    for name,e in expressions.items():
        mood=1 if e.brow_raise>.45 else -1 if e.brow_inner<-.35 or e.brow_raise<-.35 else 0
        en,bn=face.eyes_part(name),face.brows_part(name)
        add(en,54.2,eyes(eye_mode(name,e)),en+'_vis',int(name=='neutral'))
        add(bn,54.3,brows(mood),bn+'_vis',int(name=='neutral'))
    for name in face.TALKING:
        for vis in face.VISEMES:
            mn=face.mouth_part(name,vis)
            add(mn,54.6,mouth(mouth_mode(face.with_viseme(expressions[name],vis))),mn+'_vis',
                int((name,vis)==('neutral','rest')))
    def cover(d):
        for cx,cy in centers:
            k.oval(d,(cx,cy),2.6 if view!='front_3q' or cx<3. else 2.1,2.4,old.SKIN)
    add('face_blink',55.,k.piece(('blink_cover',),cover)+eyes('closed'),'face_blink_vis',0)
    return out
