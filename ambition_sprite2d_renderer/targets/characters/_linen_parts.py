"""Reusable overlapping linen wraps and trailing cloth for articulated actors.

The material is painted about the anatomical pivot. Band edges are anchored
in local coordinates (not regenerated from a frame's random seed). The same
profile painter works for a head, trunk, or tapered limb; the strip chain
uses constant-length links with overlapping ends.
"""
from __future__ import annotations

from dataclasses import dataclass
import math

from ...authoring.rig import add, sub, lerp, norm, vec


@dataclass(frozen=True)
class LinenPalette:
    ink: str = '#40312a'
    base: str = '#d8c9a3'
    alternate: str = '#cabb96'
    light: str = '#f0e3be'
    shade: str = '#9b8865'
    fold: str = '#817052'
    stain: str = '#b58c60'


LINEN = LinenPalette()
FAR_LINEN = LinenPalette('#43362e', '#a99b7e', '#9d8e72', '#cbbd9a', '#81725b', '#6b5b47', '#97734f')


def wrapped_profile(c, profile, seams, palette=LINEN, *, outline_ends=True, stains=()):
    """Paint a wound cloth surface over an ordered (y, left, right) profile.

    ``seams`` contains (height, tilt) pairs. Across a wrap, sample the
    actual profile at the slanted seam's height: a band cannot extend
    beyond the part it covers. Broad shaded edges model the overlap;
    highlights and resin patches belong to the fixed local raster.
    """
    ys = [v[0] for v in profile]
    top, bottom = ys[0], ys[-1]

    def edges(y):
        y = min(bottom, max(top, y))
        for a, b in zip(profile, profile[1:]):
            if y <= b[0]:
                t = (y-a[0])/(b[0]-a[0])
                return lerp(a[1], b[1], t), lerp(a[2], b[2], t)
        return profile[-1][1:]

    def across(u, y):
        left, right = edges(y)
        return lerp(left, right, u), min(bottom, max(top, y))

    def seam(y, tilt):
        return [across(u, y+tilt*(u-.5)+.75*math.sin(math.pi*u))
                for u in (0., .17, .34, .5, .66, .83, 1.)]

    left = [(l,y) for y,l,r in profile]
    right = [(r,y) for y,l,r in profile]
    c.poly(left+right[::-1], palette.base, None)
    # Individual wraps are broad pieces of cloth, not thin black stripes.
    # Include intermediate contour vertices so the bands follow the surface.
    bounds = [(top,0.)]+list(seams)+[(bottom,0.)]
    for j, ((y0,s0),(y1,s1)) in enumerate(zip(bounds,bounds[1:])):
        a,b = seam(y0,s0),seam(y1,s1)
        lmid = [(l,y) for y,l,r in profile if a[0][1]<y<b[0][1]]
        rmid = [(r,y) for y,l,r in profile if a[-1][1]<y<b[-1][1]]
        c.poly(a+rmid+b[::-1]+lmid[::-1], palette.alternate if j%3==1 else palette.base, None)
        # Matte occlusion on the left side and a broken highlight on each fold.
        middle = [across(.25,y) for y in ys if a[0][1]<y<b[0][1]]
        c.poly([a[0],a[2]]+middle+[b[2],b[0]]+lmid[::-1],palette.shade,None)
        if j in stains:
            yc=(y0+y1)/2
            c.spline_polygon([across(.22,yc-1.4),across(.40,yc-2.),across(.61,yc-1.1),
                              across(.68,yc+.6),across(.43,yc+1.4),across(.26,yc+.8)],
                             palette.stain,None,0,steps=5)
        if j:
            c.line(a, palette.fold, .85)
            c.line([(x,y+1.25) for x,y in a[1:-1]],palette.light,1.1)
    c.line(left,palette.ink,1.35)
    c.line(right,palette.ink,1.35)
    if outline_ends:
        c.line([left[0],right[0]],palette.ink,1.35)
        c.line([left[-1],right[-1]],palette.ink,1.35)


def wrapped_segment(c, name, a, b, ra, rb, palette=LINEN, *, length=30., bands=5, variant=0):
    """A tapered, overlapping rigid wrap raster, stretched to its solved joint."""
    dx,dy=sub(b,a)
    angle=math.degrees(math.atan2(-dx,dy))
    L=length
    with c.part(name,at=a,degrees=angle,scale_y=max(.5,norm((dx,dy)))/L,
                key=('wrapped_limb',ra,rb,L,bands,variant,palette)):
        if not c.cached:
            profile=[(-ra*.63,-ra*.48,ra*.48),(-ra*.34,-ra*.85,ra*.86),
                     (0.,-ra,ra),(.20*L,-ra*.96,ra*.96),
                     (.49*L,-(.55*ra+.45*rb),.55*ra+.45*rb),
                     (.77*L,-rb*1.07,rb*1.09),(L,-rb*.92,rb*.92),
                     (L+rb*.46,-rb*.62,rb*.65)]
            seams=[(L*(i+1)/(bands+1), (-1 if (i+variant)%3 else 1)*(2.2+(i%2)*.8)) for i in range(bands)]
            wrapped_profile(c,profile,seams,palette,outline_ends=False,stains=(1+(variant%3),))


def strip_chain(root, lengths, angles):
    """Forward kinematics for a frayed ribbon, in the projected image plane."""
    points=[root]
    for length, angle in zip(lengths,angles,strict=True):
        points.append(add(points[-1],vec(length,angle)))
    return points


def cloth_strip(c,name,a,b,width,palette=LINEN,*,tip=False,variant=0):
    """Thin cloth link with a soft overlapping fold and optional frayed end."""
    dx,dy=sub(b,a);length=max(.5,norm((dx,dy)));angle=math.degrees(math.atan2(-dx,dy))
    L=12.;r=width/2
    with c.part(name,at=a,degrees=angle,scale_y=length/L,key=('ribbon',width,palette,tip,variant)):
        if not c.cached:
            end=[(r*.66,L),(r*.25,L-1.7),(.05,L+1.4),(-r*.24,L-1.1),(-r*.68,L+.9)] if tip else [(r*.70,L+1.6),(-r*.70,L+1.6)]
            c.poly([(-r*.66,-1.5),(r*.66,-1.5),(r,3),(r*.81,8)]+end+[(-r*.85,8),(-r,3)],palette.base,palette.ink,.8)
            c.poly([(-r*.65,-1),(-r*.20,1),(-r*.28,7),(-r*.43,L),(-r*.67,L),(-r*.84,5)],palette.shade,None)
            c.line([(r*.35,1),(r*.48,5),(r*.34,L-1)],palette.light,.75)
            if variant%2:c.line([(-r*.71,5),(0,5.6),(r*.70,4.8)],palette.fold,.65)


def ribbon(c,name,points,width,palette=LINEN):
    # Distal first. The root's overlapping fold hides the next link's joint.
    for i in reversed(range(len(points)-1)):
        cloth_strip(c,f'{name}_{i}',points[i],points[i+1],width*(1-.37*i/(len(points)-1)),
                    palette,tip=i==len(points)-2,variant=i)
