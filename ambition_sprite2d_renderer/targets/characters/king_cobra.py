"""A flat cartoon king cobra, with a true open slither and a resting coil.

An articulated centerline has fixed lengths. Ground bends and raised-neck
angles are pose parameters, NOT rendered 3D surfaces. The naga-style flat
ribbon carries the inked silhouette, belly and bands; a flared part of that
same ribbon is the hood. The coil is only a resting pose. Named transition
clips connect it to the locomotion cycle without changing the strike clock.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
import math
from pathlib import Path

from PIL import Image

from ...authoring.common_draw import Canvas
from ...authoring.rig import (add, sub, mul, perp, unit, rotate_point as rot,
                             smoothstep as ease, smooth_track as track,
                             frame_phase as phase, lerp)
from ...authoring.sheet_build import build_sheet
from ...core.curves import catmull_rom_path, bezier
from ...core.measure import body_metrics_for_box
from ._art_cast_kit import enemy_metadata
from ._serpentine_contours import Ribbon, fixed_length_x_chain

TARGET_NAME = 'king_cobra'
FRAME_SIZE = (640, 304)
CX, GROUND = 320., 276.
BODY_BOX = (248, 102, 392, 277)
WINDUP_S, ACTIVE_S, RECOVERY_S = .55, .15, .60
TOTAL_S = WINDUP_S + ACTIVE_S + RECOVERY_S
STRIKE_FRAMES, STRIKE_FRAME_MS = 26, 50
FANG_CONTACT = range(12, 14)
ROWS = [('idle',8,120),('walk',12,75),('notice',8,85),
        ('attack_side',STRIKE_FRAMES,STRIKE_FRAME_MS),('hit',6,70),('death',12,90),
        ('uncoil',12,50),('coil',12,50),('turnaround',5,85)]
LOOPS = {'idle','walk'}
GROUND_LINKS, NECK_LINKS, LINK = 82, 38, 4.
N = GROUND_LINKS + NECK_LINKS
INK = '#303223'
HIDE = '#78834d'
HIDE_D = '#505a36'
HIDE_L = '#959b62'
SCALE_INK = '#5f693d'
BAND = '#d0bb80'
BAND_EDGE = '#605938'
BELLY = '#efdaaa'
BELLY_D = '#c2a573'
SCUTE = '#a88d60'
THROAT = '#625139'
EYE = '#efbc53'
MOUTH = '#71353a'
TONGUE = '#a34d55'
FANG = '#fff2d1'
ACTOR_METADATA = enemy_metadata(
    TARGET_NAME,'King Cobra','Serpentine','Standard','Medium','Walk',
    ['snake','cobra','hood','strike'],
    'A king cobra with a low, open slither and a resting coil. It raises its '
    'neck and spreads its long hood to threaten, then strikes with open jaws.')
ACTOR_METADATA['tags'] = ['enemy','history','angkor']
ACTOR_METADATA['animation_bindings']['turnaround'] = {'animation':'turnaround','events':[]}
# Named optional clips; their automatic dispatch is a gameplay/animator concern.
ACTOR_METADATA['animation_bindings']['locomotion.uncoil'] = {'animation':'uncoil','events':[]}
ACTOR_METADATA['animation_bindings']['locomotion.coil'] = {'animation':'coil','events':[]}


@dataclass(frozen=True)
class Pose:
    coil: float = 0.
    rise: float = 0.
    hood: float = .0
    wave: float = 0.
    draw_back: float = 0.
    strike: float = 0.
    gape: float = 0.
    tongue: float = 0.
    eyes: str = 'open'
    fade: float = 1.
    dead: float = 0.
    sway: float = 0.


def rest(t=0.):
    a=math.tau*t
    return Pose(coil=1.,rise=.82,hood=.69+.035*math.sin(a),
                sway=math.sin(a)*2.,tongue=ease((t-.40)/.1)*(1-ease((t-.72)/.1)))


def travel(t=0.):
    return Pose(wave=t,hood=0.,tongue=max(0.,math.sin(math.tau*t-1.4))**12)


def mix_pose(a,b,k):
    """Blend parameters, never vertex positions or finished images."""
    return Pose(**{name: lerp(getattr(a,name),getattr(b,name),k)
                   if name!='eyes' else (a.eyes if k<.5 else b.eyes)
                   for name in Pose.__dataclass_fields__})


def pose(row,t):
    threat=Pose(rise=1.,hood=1.,eyes='wide')
    if row in ('idle','turnaround'):
        return rest(t if row=='idle' else 0.)
    elif row=='walk':
        return travel(t)
    elif row in ('uncoil','coil'):
        k=ease(t if row=='uncoil' else 1-t)
        return mix_pose(rest(),travel(),k)
    elif row=='notice':
        return mix_pose(travel(),threat,ease(t))
    elif row=='attack_side':
        seconds=t*TOTAL_S
        ext=ease((seconds-WINDUP_S)/.085)*(1-ease((seconds-WINDUP_S-ACTIVE_S)/.29))
        back=ease(seconds/WINDUP_S)*(1-ease((seconds-.82)/.43))
        recovery=ease((seconds-.94)/.36)
        return Pose(rise=1-recovery,hood=(1-.88*ext)*(1-recovery),draw_back=back,
                    strike=ext,gape=(10*back+37*ext)*(1-ease((seconds-.67)/.075)),eyes='narrow' if recovery<.9 else 'open')
    elif row=='hit':
        k=math.sin(math.pi*t)
        return Pose(rise=.35*k,hood=.28*k,draw_back=.6*k,gape=10*k,eyes='shut' if k>.25 else 'open')
    elif row=='death':
        k=ease(t)
        return Pose(rise=.45*(1-k),hood=.3*(1-k),dead=k,eyes='shut',fade=1-ease((t-.74)/.26))
    else:
        raise KeyError(row)


def spine(p):
    """Tail-to-head chain in (forward, vertical, lateral) coordinates.

    The floor path unrolls by unwinding headings, not by shrinking a coil
    into a line. The sea serpent's fixed-length wave solver supplies the
    open ground headings. The raised neck is a continuous pitch track.
    """
    # The wave travels rearward. Taper the wave at the neck attachment.
    ys=[20.*math.sin(math.tau*(p.wave-j/40.))*ease(j/14.)
        for j in range(GROUND_LINKS+1)]
    ys[0]=0.
    open_pts=fixed_length_x_chain(0.,ys,[LINK]*GROUND_LINKS)
    ground=[(0.,0.,0.)]
    for j,(a,b) in enumerate(zip(open_pts,open_pts[1:])):
        walk_heading=math.atan2(b[1]-a[1],a[0]-b[0])
        # One long relaxed coil; tail tapers into its final turn.
        coil_heading=-1.15+math.tau*1.15*(j+.5)/GROUND_LINKS
        ang=lerp(walk_heading,coil_heading,p.coil)
        x,y,z=ground[-1]
        ground.append((x-LINK*math.cos(ang),y,z+LINK*math.sin(ang)))
    neck=[ground[0]]
    for j in range(NECK_LINKS):
        u=(j+.5)/NECK_LINKS
        low=track(u,[(0,-3),(.30,-11),(.67,-25),(1,-3)])
        raised=track(u,[(0,-7),(.19,-52),(.40,-100),(.65,-94),(.84,-57),(1,-8)])
        angle=lerp(low,raised,p.rise)
        angle+=p.draw_back*track(u,[(0,0),(.3,-17),(.7,-19),(1,-7)])
        angle=lerp(angle,track(u,[(0,-4),(.3,-16),(.64,-17),(1,9)]),p.strike)
        angle=lerp(angle,0.,p.dead)
        a=math.radians(angle)
        # Slight sideways head motion, independent of the grounded wave.
        lat=p.sway*.035*math.sin(math.pi*u)
        scale=math.sqrt(1-lat*lat)
        x,y,z=neck[-1]
        neck.append((x+LINK*math.cos(a)*scale,y+LINK*math.sin(a)*scale,z+LINK*lat))
    return list(reversed(ground)) + neck[1:]


def half_width(i,p,view):
    """Single inked cross-section track, narrow in transit; broad only on display."""
    s=i/N
    body=track(s,[(0,.25),(.16,6.5),(.38,13),(.66,13.6),(.82,11.6),(1,9.6)])
    # King cobra's narrow, elongated hood: tapered lower neck, a broad
    # upper shoulder, then a quick taper just below the skull.
    u=(i-GROUND_LINKS)/NECK_LINKS
    flare=ease((u-.20)/.53)*(1-ease((u-.81)/.19))
    return body + p.hood*flare*{'side':19.,'quarter':33.,'front':42.}[view]


def projected(p,view='side'):
    # This is just a layout projection of the joint coordinates, not a
    # shaded 3D model. Front and quarter use separately authored skulls.
    yaw=math.radians({'side':0,'quarter':45,'front':90}[view])
    cs,sn=math.cos(yaw),math.sin(yaw)
    xyz=spine(p)
    pts=[(x*cs-z*sn,y+.29*(z*cs+x*sn)) for x,y,z in xyz]
    if view!='side':
        # Avoid edge-on foreshortening causing an actual cusp at the foot
        # of the upright neck. The projected neck uses a hand-shaped,
        # tangent-matched elbow just as the naga uses in its frontal art.
        a,b=GROUND_LINKS-11,GROUND_LINKS+14
        start,end=pts[a],pts[b]
        direction0=unit(sub(start,pts[a-1]))
        direction1=unit(sub(pts[b+1],end))
        distance=math.dist(start,end)
        handle=min(25.,distance*.37)
        pts[a:b+1]=bezier(start,add(start,mul(direction0,handle)),
                          sub(end,mul(direction1,handle)),end,n=b-a)
    if view == 'front' and p.rise > .2:
        # In the frontal artwork, ease the foreshortened terminal bend into
        # the skull anchor without reversing the neck ribbon's normal.
        start = N-7
        y0, y1 = pts[start][1], pts[N][1]
        if y1 < y0-1.:
            for j in range(start+1,N):
                f=(j-start)/(N-start)
                pts[j]=(pts[j][0],lerp(y0,y1,1-(1-f)**1.6))
    widths=[half_width(i,p,view) for i in range(N+1)]
    # Fit the ground-contact silhouette to a common foot line. Anchor the
    # attachment of the neck in world-relative x, not at a changing crop.
    normals=[perp(unit(sub(pts[min(i+1,N)],pts[max(0,i-1)]))) for i in range(N+1)]
    bottom=max(pts[i][1]+abs(normals[i][1])*widths[i] for i in range(GROUND_LINKS+1))
    x0=CX+(35.*(1-p.coil) if view=='side' else 0.)
    # Quarter/front keep the compact resting coil centered for the turn.
    if view!='side':
        x0-=.5*(min(x for x,y in pts)+max(x for x,y in pts))
    pts=[(x+x0,y+GROUND-bottom-2.) for x,y in pts]
    return Ribbon(pts,normals,widths)


def paint_body(c, r, p, view):
    """Flat, material-coordinate artwork on the existing naga-style ribbon.

    All bands and scales follow longitudinal coordinates, including during
    the coil/uncoil transition. The olive patches are designed markings,
    not lighting or a simulated round surface. Paint a whole raised-neck
    strip so no cap or outline cuts across the flared hood.
    """
    cuts = [0, *range(11, GROUND_LINKS-5, 12), GROUND_LINKS-5, N]

    def uv(s, v):
        # Fractional longitudinal coordinates give narrow marks and curved
        # scutes without needing a denser skeleton or new spatial geometry.
        s = min(N, max(0., s))
        i = min(N-1, int(s))
        a, b = r.uv(i, v), r.uv(i+1, v)
        return (lerp(a[0], b[0], s-i), lerp(a[1], b[1], s-i))

    def vent(i):
        u = (i-GROUND_LINKS)/NECK_LINKS
        # Follow the old ventral contour, with a narrow border and scutes.
        h = ease((u-.16)/.37)*p.hood
        if view == 'front':
            w = ease((u-.08)/.35)
            return lerp(.32, -.76, w), lerp(.88, .76, w)
        elif view == 'quarter':
            return lerp(.32, -.60, h), lerp(.88, .80, h)
        else:
            return lerp(.32, -.24, h), lerp(.88, .81, h)

    def belly_uv(i, f):
        lo, hi = vent(i)
        return uv(i, lerp(lo, hi, f))

    def region(a, b, lo, hi):
        return [uv(i,lo(i)) for i in range(a,b+1)] + [uv(i,hi(i)) for i in range(b,a-1,-1)]

    def crossband(i, a, b):
        # Tapered cream chevrons with a dark margin, attached to the skin
        # as the neck flares. In front, mark both sides of the hood.
        lo, hi = vent(i)
        spans = [(-.96,lo-.035)]
        if view == 'front' and i>GROUND_LINKS+10:
            spans.append((.96,hi+.035))
        for v0,v1 in spans:
            def band_shape(width, colour):
                points = []
                for j in range(7):
                    f = j/6
                    v = lerp(v0,v1,f)
                    center = i + .62*f + .35*math.sin(math.pi*f)
                    points.append((center,v))
                left = [uv(max(a,min(b,s-width*(1-.45*j/6))),v) for j,(s,v) in enumerate(points)]
                right = [uv(max(a,min(b,s+width*(1-.45*j/6))),v) for j,(s,v) in enumerate(points)]
                c.poly(left + right[::-1], colour, None)
            band_shape(.86, BAND_EDGE)
            band_shape(.48, BAND)

    def scute(i, a, b):
        # Small convex trailing arcs give the ventral plates a definite
        # rhythm. Same line in travel and the raised throat; no shading.
        q = [belly_uv(min(b,max(a,i+.34*math.sin(math.pi*f))), f)
             for f in (.045,.24,.5,.76,.955)]
        c.line(q, SCUTE, .92)

    def hood_bar(i, a, b):
        # Four graphic dark throat bars, tapered and slightly chevroned.
        # The broad bars open naturally with the hood rather than sitting
        # as a decal in world space.
        def edge(f):
            return i + .78*math.sin(math.pi*f) + .16*(f-.5)*(view!='front')
        fs = (.02,.18,.35,.5,.65,.82,.98)
        width = .34 + .12 * math.cos(i*.73)
        upper = [belly_uv(min(b,max(a,edge(f)-width)),f) for f in fs]
        lower = [belly_uv(min(b,max(a,edge(f)+width+.10*math.sin(math.pi*f))),f) for f in fs]
        c.poly(upper + lower[::-1], THROAT, None)

    def scale_marks(a, b):
        # Staggered keeled scale indications on the olive material. Avoid
        # tracing every tiny scale at sprite size; the marks remain in the
        # olive flank and stop at the throat border. No random per-frame ink.
        for i in range(max(18,a+1),min(b-1,N-1)):
            if i % 2 or r.radii[i] < 7:
                continue
            # The neck's expanded skin has more space for parallel rows.
            lo, hi = -1., vent(i)[0]
            # Front hood shows both lateral margins; they are mirrored.
            spans=[(lo+.12,hi-.10)]
            if view=='front' and i>GROUND_LINKS+8:
                spans.append((vent(i)[1]+.08,.92))
            for v0,v1 in spans:
                if v1-v0 < .20:
                    continue
                count = 2
                for j in range(count):
                    f=(j+.48+.12*((i//2+j)%2))/count
                    v=lerp(v0,v1,f)
                    d=min(.13,(v1-v0)/(count*3.1))
                    # One open scale cusp, not a grid of dots.
                    c.line([uv(i-.44,v-d),uv(i+.04,v-d*.62),uv(i+.27,v),
                            uv(i+.04,v+d*.62),uv(i-.44,v+d)],SCALE_INK,.80)

    for a,b in zip(cuts,cuts[1:]):
        c.poly(r.strip(-1,1,a,b),HIDE,None)
        # Two broad, graphic pigment fields distinguish the flank and its
        # ventral margin. The narrow pale rim is deliberately irregular at
        # the base of the hood, not a light-source highlight.
        c.poly(region(a,b,lambda i:-.985,lambda i:-.78),HIDE_D,None)
        if view=='front':
            c.poly(region(a,b,lambda i:.82,lambda i:.985),HIDE_D,None)
        c.poly(region(a,b,lambda i:vent(i)[0]-.055,lambda i:vent(i)[1]+.045),HIDE_D,None)
        c.poly(region(a,b,lambda i:vent(i)[0],lambda i:vent(i)[1]),BELLY,None)
        def frontness(i):
            return ease((i-GROUND_LINKS-3)/13.) if view=='front' else 0.
        # Symmetric pigment at the scute edges in a frontal display.
        c.poly(region(a,b,lambda i:lerp(vent(i)[0],vent(i)[1],.78+.10*frontness(i)),
                            lambda i:vent(i)[1]),BELLY_D,None)
        if view=='front':
            c.poly(region(a,b,lambda i:vent(i)[0],
                                lambda i:lerp(vent(i)[0],vent(i)[1],.12*frontness(i))),BELLY_D,None)
        # Belly scute seams stay continuous around the throat.
        for i in range(12,N-2,3):
            if a <= i <= b:
                scute(i,a,b)
        scale_marks(a,b)
        for i in range(10, N-3, 7):
            if a-.9<=i<=b+.9:
                crossband(i,a,b)
        # Keep the throat pattern attached even on a closed neck, rather
        # than turning marks on and off in mid-uncoil.
        for i in (GROUND_LINKS+14,GROUND_LINKS+20,GROUND_LINKS+26,GROUND_LINKS+32):
            if a <= i <= b:
                hood_bar(i,a,b)
        c.line([r.uv(i,-1) for i in range(a,b+1)],INK,2.7)
        c.line([r.uv(i,1) for i in range(a,b+1)],INK,2.7)
        if a == 0:
            # The tip belongs to the rearmost strip. Drawing its cap last
            # would leak a dark dot through the hood in a front view.
            c.line([r.uv(0,-1),r.uv(0,1)],INK,1.6)


def head_pitch(p,view):
    return 0. if view=='front' else -4-7*p.draw_back+15*p.strike+8*p.dead


def paint_head(c,r,p,view):
    """Cartoon skulls authored in their own view, with a true jaw hinge."""
    anchor=r.points[-1]
    # The head stays mostly horizontal; a small pitch follows the lunge.
    d=head_pitch(p,view)
    def at(q):return add(anchor,rot(q,d))
    def poly(q,col,edge=INK,w=2.):c.poly([at(x) for x in q],col,edge,w)
    def line(q,col=INK,w=1.5):c.line([at(x) for x in q],col,w)
    def shape(q,col,edge=INK,w=2.):poly(catmull_rom_path(q,closed=True,steps=8),col,edge,w)
    def skull_shape(q):
        # Fill the neck-skull overlap, but omit the posterior seam. Ink
        # the forehead, muzzle and jaw, not the attachment to the neck.
        pts=catmull_rom_path(q,closed=True,steps=8)
        poly(pts,HIDE,None)
        line(pts[11:-9],INK,2.2)
    def eye(x,y,rx,ry):
        if p.eyes=='shut':
            line([(x-rx,y),(x,y+1),(x+rx,y)],INK,1.8)
        else:
            ry*=.76 if p.eyes=='narrow' else 1.
            c.oval(at((x,y)),rx,ry,EYE,INK,1.7,angle=d)
            c.disk(at((x+.45,y+.1)),max(1.5,ry*.62),INK,None)
            c.disk(at((x-.6,y-ry*.48)),.9,FANG,None)
            # A dark brow lid sets the eye into the crown rather than
            # making it look like a separate bead.
            line([(x-rx,y-ry*.72),(x,y-ry),(x+rx,y-ry*.72)],INK,1.15)
    if view=='front':
        # Broad, almost rectangular crown, two forward-facing eyes.
        g=p.gape*.20
        if p.gape>3:
            shape([(-18,3),(-12,14+g),(0,17+g),(12,14+g),(18,3)],MOUTH)
        shape([(-18,4+g),(-13,8+g),(0,9+g),(13,8+g),(18,4+g),(0,5+g)],BELLY,None)
        line([(-18,4+g),(-13,8+g),(0,9+g),(13,8+g),(18,4+g)],INK,1.6)
        skull=[(-25,-3),(-20,-13),(-10,-16),(10,-16),(20,-13),(25,-3),(20,4),(10,7),(-10,7),(-20,4)]
        shape(skull,HIDE)
        poly([(-18,0),(-7,1),(7,1),(18,0),(13,5),(-13,5)],BELLY,None)
        # Broad frontal/parietal shields and paired supraocular scales.
        shape([(-9,-14),(9,-14),(10,-10),(0,-7),(-10,-10)],HIDE_L,None)
        line([(-12,-14),(-10,-10),(0,-7),(10,-10),(12,-14)],HIDE_D,1.15)
        line([(0,-7),(0,-2),(-7,0)],HIDE_D,1.05)
        line([(0,-2),(7,0)],HIDE_D,1.05)
        for sign in (-1,1):
            eye(sign*17,-5,4.7,3.0)
            line([(sign*9,-9),(sign*16,-11),(sign*22,-8)],HIDE_D,1.8)
            c.oval(at((sign*8,0)),1.65,.90,INK,None,angle=d)
            line([(sign*10,1),(sign*12,5)],BELLY_D,1.0)
            line([(sign*16,1),(sign*17,4)],BELLY_D,1.0)
            line([(sign*21,-1),(sign*19,2)],HIDE_D,1.0)
        line([(-18,5.4),(-8,5),(0,4.7),(8,5),(18,5.4)],INK,1.65)
        tip=(0,8+g*.3)
    else:
        quarter=view=='quarter'
        sx=.83 if quarter else 1.
        # The skull continues the neck silhouette. A deliberate flat cheek
        # patch gives enough form without specular or depth shading.
        hinge=(-5*sx,4)
        def jaw(q):return add(hinge,rot(sub((q[0]*sx,q[1]),hinge),p.gape))
        if p.gape>3:
            poly([hinge,(31*sx,4),jaw((28,5)),jaw((0,9))],MOUTH,INK,1.4)
        shape([jaw(q) for q in [(-12,1),(-6,3),(29,3),(31,6),(23,9),(3,11),(-10,8)]],BELLY,None)
        line([jaw(q) for q in [(-9,8),(3,11),(23,9),(31,6)]],INK,1.8)
        skull=[(-15,2),(-13,-9),(-5,-14),(8,-15),(20,-12),(32,-7),(36,-2),(33,3),(21,5),(4,5),(-8,7),(-15,6)]
        if quarter:
            skull=[(x*.83,y) for x,y in skull]
        skull_shape(skull)
        # A simple lower labial patch, not a raised solid panel.
        shape([(x*sx,y) for x,y in [(4,1),(19,-1),(32,-2),(33,3),(20,5),(5,5)]],BELLY,None)
        # Large head shields. Keep them flat, angular and grouped; this is
        # a cartoon interpretation of the cobra's scale layout, not texture
        # projected from a 3D model.
        def shield(points,col):
            poly([(x*sx,y) for x,y in points],col,None)
        shield([(-11,-8),(-6,-13),(5,-14),(9,-10),(1,-8)],HIDE_L)
        shield([(10,-13),(19,-11),(22,-8),(17,-6),(14,-9)],HIDE_L)
        line([(-10*sx,-8),(-4*sx,-7),(2*sx,-10),(6*sx,-13)],HIDE_D,1.25)
        line([(6*sx,-13),(10*sx,-10),(16*sx,-10),(20*sx,-11)],HIDE_D,1.05)
        line([(18*sx,-10),(22*sx,-7),(29*sx,-6),(32*sx,-4)],HIDE_D,1.1)
        # Temporal scales and mouth plates follow the skull rather than
        # the neck, so they do not slide when the jaw opens.
        line([(-9*sx,-5),(-5*sx,-1),(1*sx,-3),(2*sx,-7)],HIDE_D,1.0)
        line([(-8*sx,1),(-3*sx,3),(1*sx,0)],HIDE_D,1.0)
        if quarter:
            eye(23,-8,3.0,2.5)
        eye(10,-5.7,4.9,3.7)
        line([(3,-10),(10,-10.8),(16,-8.5)],HIDE_D,2.0)
        c.oval(at((30*sx,-2.8)),1.6,1.0,INK,None,angle=d)
        for x in (8,14,20,26):
            line([(x*sx,1.2-(x-8)*.075),((x-1.4)*sx,4.4)],BELLY_D,.95)
        line([(2,5),(18*sx,6),(31*sx,4)],INK,1.65)
        for x in (3,10,17,24):
            line([jaw((x,5.3)),jaw((x-.8,8.2))],BELLY_D,.95)
        if p.gape>9:
            for x in (23*sx,29*sx):
                poly([(x-2,4),(x+1.6,4),(x+.2,11),(x-1,13)],FANG,INK,.8)
        tip=(35*sx,3)
    if p.tongue>.1 and p.gape<5:
        v=17*p.tongue
        a=tip;b=add(a,(v,1) if view!='front' else (0,v*.65))
        line([a,b],TONGUE,1.6)
        if view=='front':
            line([b,add(b,(-3.2,4))],TONGUE,1.2);line([b,add(b,(3.2,4))],TONGUE,1.2)
        else:
            line([b,add(b,(5,-3))],TONGUE,1.2);line([b,add(b,(5,3))],TONGUE,1.2)


def render_pose(p,view='side'):
    c=Canvas(FRAME_SIZE,super_scale=3)
    ribbon=projected(p,view)
    paint_body(c,ribbon,p,view)
    paint_head(c,ribbon,p,view)
    return c.finish(opacity=p.fade)


def _render_frame(row,i,n):
    if row=='turnaround':
        view=('side','quarter','front','quarter','side')[i]
        im=render_pose(rest(),view)
        return im.transpose(Image.Transpose.FLIP_LEFT_RIGHT) if i<2 else im
    t = i/n if row=='attack_side' else phase(i,n,row in LOOPS)
    return render_pose(pose(row,t))


def fang_hitbox():
    frames = [{'poly': []} for _ in range(STRIKE_FRAMES)]
    for i in FANG_CONTACT:
        p = pose('attack_side', i/STRIKE_FRAMES)
        anchor = projected(p, 'side').points[-1]
        d = head_pitch(p, 'side')
        frames[i]['poly'] = [add(anchor, rot(point,d)) for point in
                             ((19,2),(31,0),(36,2),(32,9),(27,14),(20,13))]
    xs, ys = zip(*(point for frame in frames for point in frame['poly']))
    return {'frames': frames, 'poly': [(min(xs), min(ys)), (max(xs), min(ys)),
                                      (max(xs), max(ys)), (min(xs), max(ys))]}


def render(out_dir,**opts):
    outputs=build_sheet(target=TARGET_NAME,rows=ROWS,render_fn=_render_frame,out_dir=Path(out_dir),
                        frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=ACTOR_METADATA,
                        body_metrics_fn=lambda w,h:body_metrics_for_box(BODY_BOX,w,h),
                        pose_bodies='authored',animation_key_map={name:name for name,_,_ in ROWS},
                        attack_hitboxes={'attack_side': fang_hitbox()})
    return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent')]


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
