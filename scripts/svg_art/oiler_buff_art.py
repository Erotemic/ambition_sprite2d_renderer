#!/usr/bin/env python3
"""Oiler's max-power form, derived from his canonical multiview source.

The five head/face/wrap/glasses layers are carried over from the normal SVG,
including the failing right eye. The expanded body has its own joints, ripped
linen and banyan remnants. The ordinary rig's pose builders remain the motion
authority; only the anatomy and the powered-up neutral stance change.
"""
from __future__ import annotations

import base64
from dataclasses import replace
import io
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

from PIL import ImageColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
import oiler_art as a
import svgkit as svg
from svgkit import smooth, path, line, capsule, ellipse

ROOT = Path(__file__).resolve().parents[2]
NORMAL = ROOT / 'ambition_sprite2d_renderer/data/characters/oiler/oiler-multiview.svg'
OUTPUT = ROOT / 'ambition_sprite2d_renderer/data/characters/oiler_buff/oiler-buff-multiview.svg'
NS = 'http://www.w3.org/2000/svg'
INK_NS = 'http://www.inkscape.org/namespaces/inkscape'
ET.register_namespace('', NS)
ET.register_namespace('inkscape', INK_NS)
ET.register_namespace('xlink', 'http://www.w3.org/1999/xlink')
HEAD_LIFT = 49.0

# All dimensions in the canonical Oiler drawing's design units. Frontal and
# quarter arms are splayed, not the profile arm translated sideways.
ANATOMY = {
    'front': ((280, 248-HEAD_LIFT), (280, 340),
              {'right': ((207,224),(180,295),(188,354)),
               'left': ((353,224),(380,295),(372,354))},
              {'right': ((248,349),(231,416),(220,483)),
               'left': ((312,349),(329,416),(340,483))}),
    # Both non-frontal views are authored facing right, even the left-side
    # artwork: the target mirrors the latter at render time. Each knee must
    # sit forward of its hip-to-ankle line so IK follows the human knee.
    'tq': ((288, 246-HEAD_LIFT), (278,340),
           {'near': ((224,224),(201,295),(215,354)),
            'far': ((335,227),(358,294),(354,352))},
           {'near': ((261,349),(260,416),(236,483)),
            'far': ((310,348),(325,414),(332,481))}),
    'side': ((279,244-HEAD_LIFT),(272,340),
             {'near': ((260,225),(244,296),(267,357)),
              'far': ((274,226),(256,296),(279,353))},
             {'near': ((279,349),(288,416),(280,483)),
              'far': ((258,349),(261,415),(244,481))}),
}


def form(view):
    return view.removesuffix('_left')


def anatomy(view):
    return ANATOMY[form(view)]


def skin(d, detail=(), near=True, **kw):
    if near:
        return a.C(d, 'skin', detail, **({'s': 7, 'l': 3.3} | kw))
    return a.cel(d, a.O['skin_sh'], a.O['skin_dk'], a.O['skin'], detail, **({'s': 6, 'l': 2.6} | kw))


def shade(points, color='skin_sh'):
    return path(smooth(points), a.O[color])


def crease(points, w=1.6):
    return line(points, a.O['skin_dk'], w)


# One set of horizontal body sections defines the thorax in all views.
# (height, transverse radius, front/back radius, fore-aft center offset).
# The pec plane only extends a little beyond the underlying rib cage; the
# lower ribs and abdominal wall carry depth continuously down to the belt.
BODY_SECTIONS = (
    (184, 23, 20, 4), (197, 51, 33, 2), (214, 73, 45, 3),
    (231, 80, 50, 4), (248, 80, 50, 4), (260, 76, 46, 3),
    (275, 69, 44, 2), (293, 59, 41, 1), (311, 51, 37, 2), (331, 44, 34, 2),
    (351, 39, 30, 1),
)


def section(y):
    for lo, hi in zip(BODY_SECTIONS, BODY_SECTIONS[1:]):
        if y <= hi[0]:
            t = max(0., (y-lo[0])/(hi[0]-lo[0]))
            return tuple(a+(b-a)*t for a,b in zip(lo[1:],hi[1:]))
    return BODY_SECTIONS[-1][1:]


def projection(view):
    mode = form(view)
    if mode == 'front': return 280., 1., 0.
    if mode == 'side': return 270., 0., 1.
    theta = math.radians(37)
    return 278., math.cos(theta), math.sin(theta)


def silhouette(view, y):
    w, d, z = section(y)
    c, co, si = projection(view)
    r = math.hypot(w*co, d*si)
    return c+z*si-r, c+z*si+r


def project(view, points):
    """Project front-surface markings onto the same cross sections as the body.

    The far pec foreshortens, while a real side plane is revealed on the
    near half. Preserve corner flags for the torn linen.
    """
    if form(view) == 'front': return points
    c,co,si = projection(view)
    out=[]
    for x,y,*rest in points:
        w,d,z = section(y)
        u=max(-.98,min(.98,(x-280)/w))
        depth=z+d*math.sqrt(1-u*u)
        out.append((c+co*w*u+si*depth,y,*rest))
    return out


def torso(view):
    mode = form(view)
    ys=[r[0] for r in BODY_SECTIONS]
    contour=[(silhouette(view,y)[1],y) for y in ys]
    contour += [(silhouette(view,y)[0],y) for y in reversed(ys)]
    if mode == 'side':
        # Shoulder blade and lats form the posterior wall. The pec has a
        # shallow lower edge, not an isolated spherical breast. The oblique
        # plane continues into the abdomen rather than sharply cutting in.
        detail=[
            shade([(235,201),(252,197),(266,213),(256,239),(247,263),
                   (246,290),(253,315),(241,309),(228,272),(225,240)]),
            # The anterior chest is a shallow muscular shelf over the ribcage.
            # Give the pec a broad lit upper plane and a lower turning plane.
            shade([(280,213),(296,211),(308,220),(318,234),(318,241),
                   (305,235),(292,230),(280,231)], 'skin_lt'),
            shade([(264,241),(280,248),(301,249),(321,241),(320,252),
                   (312,261),(298,266),(281,264),(271,257)]),
            crease([(276,255),(289,261),(302,261),(313,256),(318,250)],1.75),
            shade([(263,267),(278,269),(282,285),(278,303),(276,322),
                   (266,335),(252,326),(252,305),(250,287)]),
            crease([(268,273),(260,288),(265,308)],1.25),
            shade([(289,280),(306,278),(306,283),(297,290),(287,290)]),
            shade([(286,299),(303,298),(303,304),(294,310),(284,309)]),
            shade([(283,320),(300,319),(300,325),(291,332),(281,331)]),
            crease([(288,274),(284,292),(283,311),(280,331)],1.2),
            line([(282,212),(296,216),(309,225)],a.O['skin_lt'],2.0),
            line([(248,291),(254,307),(260,321)],a.O['skin_lt'],1.6),
        ]
        out=skin(smooth(contour),detail,s=6,l=2.7,sw=3.1)
        # The near collar strip lies on the chest surface; the rear strip
        # comes over the trapezius and disappears beneath the deltoid.
        out+=torn_linen([(291,197),(302,208),(307,219),(303,230,True),
                         (299,225,True),(300,241,True),(294,233,True),
                         (290,247,True),(290,229),(285,216)])
        out+=torn_linen([(244,196),(253,195),(258,208),(251,221,True),
                         (247,215,True),(241,233,True),(238,219),(233,220,True)])
        return out
    p=lambda pts:project(view,pts)
    detail=[]
    if mode=='tq':
        # The newly exposed side of the lat and external oblique is not
        # another pec. Keep it behind the anterior muscle markings.
        detail += [shade([(222,213),(239,207),(250,228),(244,253),(249,275),
                          (259,297),(266,323),(254,335),(237,313),(224,284),
                          (213,253),(214,230)]),
                   crease([(244,253),(245,273),(255,291)],1.35),
                   line([(234,272),(242,290),(248,307)],a.O['skin_lt'],1.7)]
    for sign in (-1,1):
        def m(pts):return p([(280+sign*x,y,*corner) for x,y,*corner in pts])
        # Broad paired pecs, distinct undercuts and side planes. Lower ribs
        # flow into a thick waist instead of a sharp wasp-waist pinch.
        detail += [# A wide convex pectoral belly, rather than an outlined flat panel.
                   shade(m([(5,222),(17,214),(34,213),(52,218),(61,228),
                            (51,225),(34,224),(19,229),(8,235)]),'skin_lt'),
                   shade(m([(3,239),(13,246),(29,250),(47,246),(62,237),(68,228),
                            (66,247),(55,261),(38,268),(20,268),(7,262),(3,255)])),
                   crease(m([(5,253),(15,260),(31,264),(46,262),(58,254),(64,244)]),2.0),
                   shade(m([(63,258),(54,275),(43,289),(40,310),(37,333),
                            (26,340),(27,317),(31,291),(45,269)])),
                   crease(m([(56,264),(44,276),(39,287)]),1.3),
                   crease(m([(48,283),(40,294),(37,307)]),1.15),
                   line(m([(9,216),(25,212),(42,214),(53,219)]),a.O['skin_lt'],2.5)]
        for y,w,dy in [(274,27,2),(295,25,0),(316,22,-2)]:
            detail += [shade(m([(4,y+10),(w-5,y+11+dy),(w,y+4),
                                (w+1,y+13),(w-5,y+18),(6,y+16)])),
                       line(m([(6,y+4),(14,y+2),(w-6,y+4+dy)]),a.O['skin_lt'],1.65)]
        detail += [crease(m([(7,270),(5,290),(6,311),(8,332)]),1.2),
                   crease(m([(31,318),(27,331),(23,339)]),1.1)]
    detail += [crease(p([(280,218),(279,232),(280,248),(280,255)]),1.65),
               ellipse(*p([(280,336)])[0],1.9,1.25,a.O['skin_dk'])]
    out=skin(smooth(contour),detail,s=6,l=2.7,sw=3.1)
    # A shirt strip is a marking on the anterior surface, not on the
    # silhouette. Its foreshortening follows the same volume as the chest.
    for sign in (-1,1):
        m=lambda pts:p([(280+sign*x,y,*rest) for x,y,*rest in pts])
        if sign<0:
            scrap=[(19,192),(36,201),(44,215),(40,229,True),(34,221,True),
                   (29,240,True),(24,233,True),(19,250,True),(18,242,True),
                   (13,247,True),(18,229),(15,217)]
        else:
            scrap=[(18,192),(32,199),(42,210),(46,227,True),(38,222,True),
                   (32,242,True),(27,230,True),(20,247,True),(22,223),(14,210)]
        out+=torn_linen(m(scrap))
    return out


def torn_linen(pts):
    # Thin fold highlight and a broken dark fold along the attached edge.
    return a.C(smooth(pts), 'shirt', [line(pts[:3],a.O['shirt_lt'],1.5),
              line([pts[1],pts[2],pts[3]],a.O['shirt_sh'],1.25)],s=3,l=1.5,sw=2.0)


def neck(view):
    (x,y),_,_,_=anatomy(view)
    mode=form(view)
    if mode=='side':
        # The nape supports the head. The throat joins the upper sternum;
        # a profile does not have two visible sternocleidomastoids.
        c=[(x-18,y-15),(x+16,y-15),(x+19,y-1),(x+24,y+11),
           (x+18,y+20),(x-5,y+21),(x-29,y+12),(x-24,y+2)]
        return skin(smooth(c),[shade([(x-17,y-8),(x+12,y-7),(x+14,y+2),
                                    (x+5,y+12),(x-15,y+6)]),
                               crease([(x-9,y-1),(x+5,y+9),(x+16,y+13)],1.4)],
                    s=3,l=1.7,edges=[c[:4],c[-2:]+c[:1]])
    # Neck is a short cylinder, with the traps already in the thorax.
    w=23 if mode=='front' else 21
    c=[(x-w,y-15),(x+w,y-15),(x+w*.94,y+2),(x+w*1.13,y+13),
       (x+w*.67,y+20),(x,y+24),(x-w*.75,y+19),(x-w*1.13,y+12),(x-w*.94,y+2)]
    return skin(smooth(c),[shade([(x-w*.65,y-8),(x+w*.62,y-6),(x+w*.55,y+3),
                                  (x+w*.16,y+13),(x-w*.24,y+11),(x-w*.67,y+7)]),
                           crease([(x-w*.53,y+1),(x-w*.26,y+12),(x,y+20)],1.4),
                           crease([(x+w*.53,y+1),(x+w*.24,y+12),(x,y+20)],1.4)],
                s=3,l=1.7,edges=[c[:3],c[-2:]+c[:1]])


def fist_geometry(view, side):
    """One shared hand model, seen from a natural partly pronated grip.

    Avoid both a full palm-facing view and a straight-on flat knuckle row.
    The wrist radius is derived from the same camera used for the artwork.
    """
    mode = form(view)
    right = (side == 'right') if mode == 'front' else (side == 'near') != a.left()
    spec = a.HAND_SPEC.scaled(length=1.10, width=1.20)
    spec = replace(spec, palm_length=spec.palm_length*.96,
                   wrist_half_depth=spec.wrist_half_depth*1.45)
    if not right:
        spec = spec.mirrored()
    if mode == 'front':
        roll = 38 if right else -38
    else:
        roll = (43 if mode == 'side' else 40) if right else (137 if mode == 'side' else 140)
    scale = 1.05 if side != 'far' else .95
    r = math.radians(roll)
    radius = scale*math.hypot(spec.wrist_half_width*math.cos(r),
                              spec.wrist_half_depth*math.sin(r))
    return spec, roll, scale, radius


def arm(view, side, piece):
    _,_,arms,_=anatomy(view)
    sh,el,wr=arms[side]
    near=side!='far' and (form(view)!='front' or side=='right')
    # In front both arms receive the full skin palette; the far three-quarter
    # and profile limbs are deliberately darker and slightly foreshortened.
    lit=near or form(view)=='front'
    k=1 if lit else .86
    # Work in an outer/inner anatomical frame. Positive width is lateral;
    # this keeps the biceps/triceps placement coherent on both front arms.
    outer=1 if side in ('right','near') else -1
    if piece=='upper':
        f=a.frame(sh,a.ang(sh,el)); L=math.dist(sh,el)
        def pts(ps):return [f(t*L,s*k*outer) for t,s in ps]
        contour=pts([(-.25,0),(-.17,-19),(.03,-30),(.24,-29),(.42,-27),(.63,-29),
                     (.82,-22),(1.05,-15),(1.15,0),(1.07,15),(.82,23),(.57,29),
                     (.34,32),(.11,34),(-.13,24)])
        # Deltoid cap above a separate biceps belly and broad triceps.
        detail=[shade(pts([(.05,26),(.20,31),(.41,26),(.56,12),(.44,6),(.31,19),(.12,21)])),
                shade(pts([(.35,-17),(.47,-25),(.68,-24),(.89,-15),(1.04,-6),(.81,-7),(.61,-12),(.45,-9)])),
                shade(pts([(.55,23),(.76,18),(.98,7),(1.06,1),(.85,4),(.66,11)])),
                crease(pts([(.21,-20),(.34,-12),(.44,0),(.36,13)]),1.45),
                crease(pts([(.48,-7),(.68,-10),(.88,-5)]),1.55),
                crease(pts([(.68,12),(.84,10),(.98,3)]),1.25),
                line(pts([(-.04,12),(.10,22),(.23,23)]),a.O['skin_lt'],2.5),
                line(pts([(.49,-16),(.63,-18),(.75,-13)]),a.O['skin_lt'],2.0)]
        # Don't ink a complete ring across the elbow or shoulder socket.
        return skin(smooth(contour),detail,near=lit,sw=2.6,
                    edges=[contour[1:8],contour[9:]+contour[:2]])
    if piece=='lower':
        _, _, _, wrist_radius = fist_geometry(view, side)
        # pts scales lateral dimensions by k, so compensate at the wrist.
        wrist_width = (wrist_radius + .45) / k
        f=a.frame(el,a.ang(el,wr)); L=math.dist(el,wr)
        def pts(ps):return [f(t*L,s*k*outer) for t,s in ps]
        contour=pts([(-.25,0),(-.19,-13),(.04,-19),(.23,-24),(.46,-23),(.75,-15),
                     (1.08,-wrist_width),(1.08,wrist_width),(.78,15),(.43,24),(.20,23),(-.11,15)])
        detail=[shade(pts([(-.06,-11),(.19,-21),(.44,-19),(.81,-11),(1.04,-8),(.77,-5),(.43,-9)])),
                shade(pts([(.07,14),(.27,20),(.52,17),(.75,9),(.40,10),(.21,10)])),
                crease(pts([(.10,11),(.37,15),(.62,8),(.88,5)]),1.4),
                crease(pts([(.80,-4),(.95,-3),(1.02,-5)]),1.0),
                line(pts([(.23,0),(.43,-1),(.69,3)]),a.O['skin_lt'],2.2)]
        return skin(smooth(contour),detail,near=lit,sw=2.5,edges=[contour[1:7],contour[7:]])
    # Reuse the actual shared 3D hand model, with a closed fist and thicker
    # palm/wrist proportions. The wrist stub fades under the forearm.
    spec, roll, scale, _ = fist_geometry(view, side)
    rgba=lambda key:ImageColor.getcolor(a.O[key],'RGBA')
    style=a.HandStyle(flesh=rgba('skin' if lit else 'skin_sh'),shade=rgba('skin_sh' if lit else 'skin_dk'),
        seam=rgba('skin_dk'),seam_width=1.05,ink=ImageColor.getcolor(a.INK,'RGBA'),
        highlight=rgba('skin_lt'),nail=rgba('skin_lt'),nail_shine=rgba('skin_lt'),ink_width=2.6,light_strength=.19)
    cam=a.Camera((57,57),math.degrees(a.ang(el,wr)),roll,scale,pitch=0)
    im=a.draw_hand(spec,a.POSES['fist'],cam,(114,114),style,ss=4,wrist='fade').image
    box=im.getbbox(); buf=io.BytesIO();im.crop(box).save(buf,format='PNG')
    x0,y0=svg.P(wr[0]+box[0]/4-57,wr[1]+box[1]/4-57)
    return [f'<image x="{x0:.3f}" y="{y0:.3f}" width="{(box[2]-box[0])/4:.3f}" height="{(box[3]-box[1])/4:.3f}" xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"/>']


def legs(view, side, piece):
    _,_,_,leg=anatomy(view); hp,kn,an=leg[side]; front=form(view)=='front'
    near=side!='far'; toe=0 if front else (25 if form(view)=='side' else 15)
    if piece=='foot':
        svg.transform((an[0],an[1],1.23))
        try:return a.leg_piece(hp,kn,an,toe,piece,near,front)
        finally:svg.transform(None)
    f=a.frame(hp if piece=='thigh' else kn,a.ang(hp,kn) if piece=='thigh' else a.ang(kn,an))
    L=math.dist(hp,kn) if piece=='thigh' else math.dist(kn,an)
    def pts(ps):return [(*f(t*L,s),*rest) for t,s,*rest in ps]
    def cloth(c,details,edges=None):
        if near:return a.C(smooth(c),'buff_pants',details,s=5,l=2.6,sw=2.5,edges=edges)
        return a.cel(smooth(c),a.O['buff_pants_sh'],'#35271f',None,details,s=4,sw=2.5,edges=edges)
    if piece=='thigh':
        c=pts([(-.19,-21),(.08,-28),(.38,-30),(.65,-25),(.95,-18),(1.11,-16),
               (1.11,16),(.93,20),(.64,28),(.35,31),(.07,27),(-.18,21)])
        detail=[path(smooth(pts([(.05,17),(.36,25),(.64,23),(.93,15),(.86,6),(.59,12),(.28,16)])),a.O['buff_pants_sh']),
                line(pts([(.07,-16),(.32,-19),(.66,-14)]),a.O['buff_pants_lt'],2.0),
                line(pts([(.60,17),(.77,8),(.86,5)]),a.O['buff_pants_sh'],1.5),
                line(pts([(.84,-15),(.92,-5),(.96,2)]),a.O['buff_pants_sh'],1.6)]
        # A slit in one thigh; a small exposed patch breaks up the large cloth plane.
        if near and side in ('near','right'):
            rip=pts([(.51,-10,True),(.58,-17,True),(.72,-12,True),(.69,-3,True),(.61,-5,True),(.57,3,True)])
            detail += skin(smooth(rip),[],sw=1.7)
        return cloth(c,detail,[c[1:6],c[6:]])
    # Cloth wraps the upper calf. A ragged hem lies over the leather boot,
    # rather than a separate circular kneepad at the knee.
    boot=smooth(pts([(.37,-17),(.38,0),(.37,17),(.70,14),(1.13,12,True),(1.13,-12,True),(.70,-13)]))
    detail=[line(pts([(.50,-9),(.69,-8),(.94,-7)]),a.O['boot_lt'],2.1),
            line(pts([(.85,-10),(.89,0),(.87,10)]),a.O['boot_sh'],1.4)]
    out=a.C(boot,'boot',detail,s=4,l=2.8) if near else a.far(boot,'boot')
    hem=pts([(-.24,-17),(0,-19),(.30,-20),(.48,-18),(.56,-19,True),(.52,-11,True),
             (.68,-6,True),(.53,0,True),(.64,8,True),(.50,12,True),(.57,19,True),(.26,20),(0,18),(-.24,16)])
    folds=[line(pts([(.09,-12),(.23,-7),(.40,-8)]),a.O['buff_pants_lt'],1.7),
           line(pts([(.13,12),(.31,8),(.42,12)]),a.O['buff_pants_sh'],1.4)]
    return out+cloth(hem,folds,[hem[1:-1]])


def waist(view, belt_only=False):
    mode=form(view)
    l,r=silhouette(view,338)
    # Belt and top of the pelvis meet the lower thorax in every direction.
    # Buckle stays at the anterior surface rather than the silhouette centre.
    cx=project(view,[(280,344)])[0][0] if mode!='side' else r-6
    center=(l+r)/2
    c=[(l+1,334),(r-1,334),(r+5,355),(r-9,374),
       (center,376),(l+9,374),(l-5,355)]
    belt=[(l-1,338),(center,340),(r+1,338),(r+1,349),
          (center,352),(l-1,349)]
    if not belt_only:
        return a.C(smooth(c),'buff_pants',[line([(cx,352),(cx-1,361),(cx-5,370)],a.O['buff_pants_sh'],1.5)],s=3,l=1.5,sw=2.4,edges=[c[:2],c[2:4],c[-2:]])
    return a.C(smooth(belt),'boot',s=3,l=2,sw=2.2)+a.buckle(cx,345,10 if mode=='side' else 17 if mode=='tq' else 21,11)


def tatters(view, side):
    # Banyan fragments attach to their own thighs and follow the leg in kicks.
    # Preserve one complete stretch of gold edging; uneven broken ends signal
    # actual torn cloth rather than two symmetrical decorative straps.
    _,_,_,leg=anatomy(view);hp,kn,_=leg[side]
    f=a.frame(hp,a.ang(hp,kn));L=math.dist(hp,kn)
    outer=1 if side in ('right','near') else -1
    def pts(ps):return [(*f(t*L,w*outer),*rest) for t,w,*rest in ps]
    if form(view)=='side' and side=='far':return []
    long=side in ('right','near')
    raw=[(-.15,19),(-.01,34),(.36,37),(.74,30),(.96,37,True),(.83,22,True),
         (1.11,16,True),(.86,12,True),(.94,5,True),(.51,12),(.18,10)] if long else [(-.14,18),(-.01,32),(.30,36),(.63,32),(.78,40,True),(.67,23,True),(.88,15,True),(.63,13,True),(.47,8),(.12,12)]
    c=pts(raw)
    folds=[line(pts([(-.07,27),(.30,29),(.57,23),(.80,19)]),a.O['gown_lt'],2.5),
           line(pts([(.13,15),(.39,18),(.65,13)]),a.O['gown_sh'],1.8),
           line(pts([(-.01,30),(.27,32),(.48,31),(.70,26)] if long else [(-.01,27),(.27,31),(.57,28),(.70,32)]),a.O['lining'],4.8),
           line(pts([(.03,29),(.26,31),(.48,30)]),a.O['lining_lt'],1.4)]
    return a.C(smooth(c),'gown',folds,s=4,l=2,sw=2.2)


def joints(view):
    neck_pt,waist_pt,arms,legs_=anatomy(view)
    out={'waist':waist_pt,'neck':neck_pt}
    for side,(sh,el,wr) in arms.items():
        out.update({f'{side}_shoulder':sh,f'{side}_elbow':el,f'{side}_wrist':wr,
                    f'{side}_handtip':a._tip(el,wr,26)})
    for side,(hp,kn,an) in legs_.items():
        toe=0 if form(view)=='front' else (26 if form(view)=='side' else 15)
        out.update({f'{side}_hip':hp,f'{side}_knee':kn,f'{side}_ankle':an,f'{side}_toe':(an[0]+toe,an[1]+13)})
    return out


def make_svg():
    root=ET.parse(NORMAL).getroot()
    root.set('data-character-design','oiler-max-power-v7')
    a.use('blue_gold'); a.O.update(buff_pants='#65503e',buff_pants_sh='#443329',buff_pants_lt='#836950'); a._N[0]=0
    for idx,layer in enumerate(root):
        view=layer.get('data-view-key')
        if view is None:continue
        svg.configure(dx=a.W*idx,dy=0,ink=a.INK,ow=a.OW,colors={})
        a.O['facing']='left' if view.endswith('_left') else 'right'
        a._MAP.update(sq=None,mirror=False,dx=0.,dy=0.)
        # Keep original authored face layers exactly, apart from height. They
        # remain independently keyed, with original asymmetry and sunglasses.
        for g in list(layer):
            if g.get('data-rig-bone')=='head':
                g.set('transform',f'translate(0 {-HEAD_LIFT})')
            else:layer.remove(g)
        def add(name,bone,z,paint):
            body=a._with_ids(paint,f'buff-{view}-{name}')
            tag=(f'<g xmlns="{NS}" xmlns:inkscape="{INK_NS}" id="buff-{view}-{name}" '
                 f'inkscape:label="{name}" data-rig-part="{name}" data-rig-bone="{bone}" data-rig-z="{z}">'
                 +''.join(body)+'</g>')
            layer.append(ET.fromstring(tag))
        _,_,arms,leg=anatomy(view)
        for side in leg:
            z=10 if side in ('far','left') else 20
            for piece,bone_suffix in [('thigh','leg_u'),('shin','leg_l'),('foot','leg_foot')]:
                bn=f'{side}_{bone_suffix}';add(bn,bn,z,legs(view,side,piece));z+=1
        add('pelvis_yoke','pelvis',9,waist(view))
        add('bare_torso','torso',30,torso(view))
        add('belt','pelvis',41,waist(view,belt_only=True))
        for side in leg:
            remnant=tatters(view,side)
            if remnant:add(f'{side}_torn_banyan',f'{side}_leg_u',27,remnant)
        add('neck','torso',50,neck(view))
        for side in arms:
            z=6 if side=='far' else 77 if side in ('near','right') else 72
            add(f'{side}_arm_l',f'{side}_arm_l',z,arm(view,side,'lower'))
            add(f'{side}_arm_u',f'{side}_arm_u',z+1,arm(view,side,'upper'))
            add(f'{side}_hand',f'{side}_arm_hand',z+2,arm(view,side,'hand'))
        layer[:]=sorted(layer,key=lambda e:float(e.get('data-rig-z','0')))
        jg=ET.SubElement(layer,f'{{{NS}}}g',{'id':f'{view}-joints',f'{{{INK_NS}}}label':'Joints'})
        for name,(x,y) in joints(view).items():
            X,Y=svg.P(x,y)
            ET.SubElement(jg,f'{{{NS}}}circle',{'id':f'{view}-joint-{name}','data-rig-joint':name,'cx':str(X),'cy':str(Y),'r':'1.2','fill':'#ff00ff'})
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    ET.indent(root,space='  ')
    ET.ElementTree(root).write(OUTPUT,encoding='utf-8',xml_declaration=True)
    return OUTPUT


if __name__=='__main__':
    print(make_svg())
