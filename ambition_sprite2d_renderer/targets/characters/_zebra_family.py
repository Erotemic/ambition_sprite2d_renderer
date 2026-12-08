"""Zebra pelage and crest anatomy on the common articulated equine rig.

The coat is drawn in each part's own frame. Species-specific tapered bands wrap the
barrel, neck, and rump; limb-local bands bend with the bones. No per-pose
marking rasters or separate locomotion implementation are necessary.
"""
from __future__ import annotations

import math
from contextlib import contextmanager
from dataclasses import replace

from PIL import Image, ImageChops

from ...authoring.common_draw import Canvas
from ...authoring.rig import add, rotate_point as rot
from ...core.curves import bezier, catmull_rom_path
from ._equine_family import EquineArt, LAND_POSTURE, Palette


PALETTES = {
    'grevys_zebra': Palette(
        '#17191b', '#f3f1e9', '#fffdf7', '#dfddd5', '#bdbbb4', '#ffffff',
        '#aaa8a1', '#202225', '#55585b', '#232528', '#151719', '#535457',
        '#7b7c80', '#dcc7b7', '#846345', '#362220', '#fbf6e8',
    ),
    'plains_zebra': Palette(
        '#19191a', '#f2eee4', '#fffaf0', '#d4cfc4', '#b5afa5', '#ffffff',
        '#393638', '#202124', '#535357', '#242324', '#141415', '#535154',
        '#828488', '#d5c1af', '#765039', '#3b241f', '#f9f4e4',
    ),
}


class ZebraArt(EquineArt):
    def __init__(self, species: str):
        self.kind = species
        self.fine = species == 'grevys_zebra'
        posture = replace(LAND_POSTURE, body_y=-8., neck_pitch=19., head_pitch=7.,
                          fore_scale=1.075, hind_scale=1.02, shoulder=.74,
                          barrel_span=1.31, neck_length=.94) if self.fine else replace(
                              LAND_POSTURE, body_y=1., neck_pitch=24., head_pitch=4.,
                              fore_scale=.975, hind_scale=.92, shoulder=1.05,
                              barrel_span=1.25, neck_length=.83)
        super().__init__('horse', posture=posture, target_name=species,
                         palette=PALETTES[species], fire_capable=False)
        self.BODY_BOX = (104, 106 if self.fine else 113, 289, 307)

    def metadata(self):
        species = self.kind
        common_traits = ['animal', 'quadruped', 'equid', 'zebra', 'no_hands', 'savanna']
        display = "Grevy's Zebra" if species == 'grevys_zebra' else 'Plains Zebra'
        desc = {
            'grevys_zebra': "Tall, long-legged zebra with narrow close-set stripes, a bright white belly, large rounded ears and an upright mane.",
            'plains_zebra': "Compact zebra with broader shadow-striped bands, a rounder body, black muzzle shading and a short upright mane.",
        }[species]
        metadata=super().metadata()
        metadata['actor']['display_name']=display
        metadata['body']['traits']=common_traits
        metadata['tags']=common_traits
        metadata['animation_bindings'].pop('locomotion.fly',None)
        metadata['authoring_description']=desc
        metadata['gameplay_description']=(
            'Zebra walking, galloping, swimming, rearing, biting, kicking and collapse poses. '
            'Both species use the shared equine rig with species-specific pelage and silhouette.')
        return metadata


    @contextmanager
    def clipped_marks(self, c):
        """Constrain the coat to its already-painted local silhouette.

        Paint a single transparent material layer and composite it into the
        anatomical raster before eyes, nostrils, or the limb contour edges.
        The part's transform and cached geometry remain unchanged.
        """
        body = c.local
        c.local = Canvas(body.size, body.s, transform=body.transform)
        try:
            yield
            ink = c.local.image
            ink.putalpha(ImageChops.multiply(ink.getchannel('A'), body.image.getchannel('A')))
            body.image.alpha_composite(ink)
        finally:
            c.local = body

    def band(self, c, knots, widths, color=None):
        """Tapered curved ribbon; widths are full widths normal to the path."""
        # Sample the centerline and its width on the same spline parameter.
        pts = catmull_rom_path(knots, closed=False, steps=6)
        samples = catmull_rom_path([(float(i), w) for i,w in enumerate(widths)], closed=False, steps=6)
        left, right = [], []
        for i, ((x,y), (_,w)) in enumerate(zip(pts, samples)):
            ax,ay = pts[max(0,i-1)]
            bx,by = pts[min(len(pts)-1,i+1)]
            d = max(.001,math.hypot(bx-ax,by-ay))
            r = max(.18,w/2)
            nx,ny = -(by-ay)/d*r,(bx-ax)/d*r
            left.append((x+nx,y+ny)); right.append((x-nx,y-ny))
        c.poly(left+right[::-1], color or self.p.INK, None)

    def coat_marks(self, c, region, view):
        if c.cached:
            return
        with self.clipped_marks(c):
            {'torso':self.torso_marks,'neck':self.neck_marks,'head':self.head_marks}[region](c,view)

    def torso(self, c, at, pitch, view):
        if view == 'front':
            return super().torso(c, at, pitch, view)
        with c.part('torso', key=('zebra_torso', view), at=at, degrees=pitch):
            if c.cached:
                return
            center = c.center[0]
            scale = self.posture.barrel_span
            c.local.transform = lambda p: (center + (p[0]-center)*scale, p[1])
            q = view == 'quarter'
            back, front = (-55, 52) if q else (-65, 64)
            # Grevy's is long-bodied with a flatter back, a narrower chest,
            # and a pale ventral surface. Plains has a rounder barrel and croup.
            bottom = 36 if self.fine else 44
            outline = [(back, -12), (back+5, -35), (back+23, -39),
                       (-15, -33), (12, -36), (front-17, -40),
                       (front+1, -24), (front+4, -4), (front-7, 22),
                       (front-25, bottom-5), (6, bottom+4),
                       (-20, bottom-4), (back+19, bottom-13), (back+5, 11)]
            c.spline_polygon(outline, self.p.COAT, self.p.INK, 1.55, steps=8)
            self.coat_marks(c, 'torso', view)
            # Soft light across the barrel tones the dark bands as well as
            # the white fur. Work only inside the existing part alpha.
            image = c.local.image
            bbox = image.getbbox()
            crop = image.crop(bbox)
            alpha = crop.getchannel('A')
            height = crop.height
            for color, strength in [('#e5e1d6', lambda t: 24*max(0.,1-abs(t-.19)/.42)),
                                    ('#514b47', lambda t: 50*max(0.,(t-.56)/.44)**1.5)]:
                profile = Image.new('L', (1, height))
                profile.putdata([round(strength(y/max(1,height-1))) for y in range(height)])
                mask = profile.resize(crop.size)
                crop = Image.composite(Image.new('RGBA',crop.size,color), crop, mask)
            crop.putalpha(alpha)
            image.paste(crop,bbox[:2])

    def torso_marks(self, c, view):
        fine = self.fine
        if view == 'front':
            # Chest bands wrap around the sternum rather than forming columns.
            for j in range(8 if fine else 5):
                y=-37+j*(8.8 if fine else 14.)
                w=3.7 if fine else 7.8
                self.band(c,[(-43,y-10),(-19,y),(0,y+9),(19,y),(43,y-10)], [w,w,w,w,w])
            return
        # Side and quarter have distinct projected widths. Map all band knots
        # into the local torso's coordinate system before drawing.
        sx=.83 if view=='quarter' else 1.
        def B(knots, widths, color=None):
            self.band(c,[(x*sx,y) for x,y in knots], [w*sx for w in widths], color)
        # Lay out the pattern on the coat rather than stamping uniform
        # straight lines. The rear bands arc into the rump and haunch;
        # the flank ribbons terminate at the Grevy's white belly.
        if fine:
            for j in range(10):
                y = -50 + j*7.8
                B([(-80,y-8),(-66,y-4),(-56,y+2),(-49,y+11),(-45,y+19)],
                  [3.7,4.0,3.8,3.4,1.8])
            for j in range(15):
                x = -41 + j*5.9 + .4*math.sin(j*1.8)
                tip = 24 + 2.5*math.cos(j*.72) + 1.2*math.sin(j*2.1)
                bend = 1.5*math.sin(j*.39)
                B([(x-5,-48),(x-2,-27),(x+bend,-8),(x+3+bend,9),(x+4+bend,tip)],
                  [3.8,3.8,3.45+0.2*math.sin(j),3.1,.1])
            # The last stripe meets the shoulder rather than leaving a
            # rectangular white patch just behind the foreleg.
            B([(47,-47),(50,-24),(54,-5),(49,15),(46,34)], [4.4,4.6,4.1,3.4,.2])
        else:
            # The rump is a series of concentric sweeping arcs, rather
            # than several stripes converging into a black patch.
            for knots,w in [
                ([(-62,-47),(-65,-32),(-72,-20),(-83,-13)],9.),
                ([(-49,-49),(-53,-31),(-59,-15),(-69,-4),(-79,0)],10.),
                ([(-34,-49),(-37,-29),(-45,-8),(-56,9),(-73,22)],10.5),
                ([(-20,-49),(-20,-29),(-26,-7),(-35,17),(-49,43)],10.5),
            ]:
                B(knots,[w]*len(knots))
            # Broad, irregular vertical bands continue to the belly.
            for x,w,bend in [(-4,10.,-1),(14,11.,3),(33,10.,4),(51,9.,-2)]:
                B([(x-9,-51),(x-5,-29),(x+bend*.4,-5),(x+bend,18),(x+bend-2,50)],
                  [w*.90,w,w*1.06,w,w*.81])
            # A secondary branch of the haunch stripe fans out into the
            # widening ventral flank, avoiding a triangular unstriped gap.
            B([(-16,-20),(-15,-7),(-19,11),(-24,27),(-26,49)],
              [.4,4.5,6.6,7.3,7.])
            # A faint brown-grey shadow stripe between a few main stripes.
            # This varies by population, so keep it subsidiary to the pattern.
            for x in (5,24):
                B([(x-7,-38),(x-2,-16),(x+2,5),(x+4,26),(x+2,41)],
                  [.4,1.4,2.,1.7,.2], '#9d9588')

    def neck_profile(self, view):
        """Dorsal and ventral curves, also used to root the crest."""
        top = 12 if view == 'quarter' else 18
        back = bezier((top-18, -79), (top-31, -64), (-29, -28), (-40, 1), n=24)
        throat = catmull_rom_path([(top+16,-79),(top+15,-67),(23,-43),
                                  (24,-23),(28,-7),(25,10),(17,23)],
                                 closed=False, steps=6)
        return back, throat

    def neck(self, c, base, pitch, view, sway):
        if view == 'front':
            return super().neck(c, base, pitch, view, sway)
        back, throat = self.neck_profile(view)
        # The moving neck overlaps the shoulder with an opaque curved
        # attachment. Hide the raster boundary in a coat stripe rather than
        # making the animal's skin translucent. The near foreleg covers the
        # forward portion of the attachment in side and quarter views.
        with c.part('neck', key=('zebra_neck', view), at=base, degrees=pitch,
                    parent='torso', scale_y=self.posture.neck_length):
            if not c.cached:
                cap = catmull_rom_path([back[-1],(-35,12),(-23,22),(-5,29),throat[-1]],
                                        closed=False,steps=6)
                c.poly(back+cap[1:]+throat[::-1], self.p.COAT, None)
                # Opaque, low-contrast throat plane. The coat markings remain
                # opaque even where the neck covers the torso.
                with self.clipped_marks(c):
                    self.shape(c,(23,-58),((14,-30),(19,-10),(17,5)),
                               ((12,17),(5,24),(-5,30)),((18,34),(34,13),(34,-11)),
                               ((33,-29),(31,-50),(23,-58)),fill=self.p.SHADE,edge=None)
                self.coat_marks(c, 'neck', view)
                with self.clipped_marks(c):
                    # Follow the cap, with the stripe entirely inside the
                    # silhouette. It reads as a curved scapular marking.
                    self.band(c,[(-41,0),(-35,10),(-23,20),(-5,27),(18,23)],
                              [4.2,5.2,5.0,4.6,2.4] if self.fine else
                              [5.5,6.5,7.5,7.0,3.5])
                    # Small branching shoulder stripe divides the triangular
                    # field between the last neck band and the attachment.
                    if self.fine:
                        self.band(c,[(-37,-1),(-29,6),(-20,13),(-10,21),(-2,25)],
                                  [1.8,3.2,3.6,3.0,.3])
                # The only ink contours are those on the external silhouette.
                c.line(back[:-3], self.p.INK, 1.35)
                c.line(throat[2:-1], self.p.INK, 1.35)
        self.neck_mane(c, base, pitch, view, sway)
        return add(base, rot((12 if view=='quarter' else 18,-78*self.posture.neck_length),pitch))

    def neck_marks(self,c,view):
        fine=self.fine
        if view=='front':
            for j in range(14 if fine else 9):
                y=-86+j*(7.6 if fine else 12.5)
                w=3.8 if fine else 7.2
                self.band(c,[(-39,y-7),(-18,y+2),(0,y+8),(18,y+2),(39,y-7)], [w]*5)
            return
        n=14 if fine else 8
        # Ribbons sweep from the dorsal crest toward the lower throat;
        # near the withers they flare down onto the shoulder.
        for j in range(n):
            t=(j+.15)/(n-1)
            y=-85+91*t
            w=(4.0 if fine else 8.1)*(1+.09*math.sin(j*1.7))
            rise=16+15*t
            self.band(c,[(-47,y-9),(-24,y-5),(-5,y+rise*.28),
                         (13,y+rise*.72),(40,y+rise)], [w*.9,w,w,w*.93,w*.55])

    def head_marks(self,c,view):
        fine=self.fine
        if view=='front':
            for j in range(5 if fine else 4):
                x=2.8+j*(3.6 if fine else 4.7)
                for sign in (-1,1):
                    a=sign*x
                    self.band(c,[(a*.55,-31),(a,-20),(a*1.12,-9),
                                 (a*.85,3),(a*.55,20)], [2.1 if fine else 3.1]*4+[.3])
            return
        sx=.76 if view=='quarter' else 1.
        def B(points,widths):
            self.band(c,[(x*sx,y) for x,y in points],[w*sx for w in widths])
        # Non-crossing stripes follow the bridge toward the nose; nested
        # cheek arcs curl around the eye and run down to the jawline.
        for j in range(7 if fine else 4):
            x=-9+j*(4.7 if fine else 8.2)
            w=2.5 if fine else 4.4
            B([(x-5,-35),(x,-25),(x+7,-14),(x+14,-5),(x+21,4),(x+24,13)],
              [w,w,w,w*.95,w*.8,.3])
        for j in range(6 if fine else 4):
            y=-23+j*(6.0 if fine else 9.0)
            w=2.5 if fine else 4.5
            B([(-30,y),(-20,y+4),(-12,y+13),(-5,y+19),(3,y+23),(15,y+25)],
              [w,w,w,w,w*.8,.45])
        # Extend the front-most cheek marking toward the lip, without
        # painting across the muzzle or covering the nostril.
        B([(11,4),(20,7),(27,12),(32,18)], [2.5 if fine else 4.5]*3+[.6])

    def head(self,c,at,angle,view,jaw,blink,ear_sway):
        if view=='front':
            return super().head(c,at,angle,view,jaw,blink,ear_sway)
        q=view=='quarter'
        sx=.76 if q else 1.
        # Lift the muzzle as the jaw opens, rather than tipping both lips
        # downward with the reaching neck. The skull still follows the poll.
        angle -= min(21., jaw*.60)
        # The narrower Grevy's head has a slightly longer bridge. In a
        # three-quarter view all muzzle and hinge landmarks foreshorten
        # together, so upper and lower lip cannot drift apart.
        length=55 if self.fine else 51
        def P(x,y): return (x*sx,y)
        def H(x,y): return add(at,rot(P(x,y),angle))
        def shape(start,*segs,**kwargs):
            self.shape(c,P(*start),*(tuple(P(*p) for p in seg) for seg in segs),**kwargs)
        for j,(x,y) in enumerate(((-17,-14),(-4,-23))):
            a=angle+ear_sway+(-19 if j==0 else 9)-self.posture.neck_pitch*.42
            self.ear(c,'ear_far' if j==0 else 'ear_near',H(x,y),a,j==1,False)
        # The lips share a common rest profile. A short, muscular jaw
        # rotates around the mandibular joint; a dark oral cavity is drawn
        # behind both lips rather than leaving a transparent triangular hole.
        hx,hy=-9,4
        opening = max(0., min(21., jaw * .60))
        def J(x,y): return P(x-hx,y-hy)
        def jshape(start,*segs,**kwargs):
            self.shape(c,J(*start),*(tuple(J(*p) for p in seg) for seg in segs),**kwargs)
        tip=length-3
        corner=(length-26,14)
        seam=[corner,(length-16,17),(length-8,18),(tip,17)]
        # The rear cheek remains covered by the head and jaw. Only the
        # anterior opening is exposed. Derive the cavity from the same lip
        # landmarks as the jaw, not a guessed mouth-sized black rectangle.
        # Attack/rear/hit are stepped clips; quantize the local cavity shape
        # and jaw angle together to reuse matching local rasters.
        opening=round(opening,1)
        def lower(p):
            return add(P(hx,hy),rot(J(*p),opening))
        show_teeth = opening >= 8.
        if opening > 0:
            # The mouth is open to the air at its front. The dark tissue at
            # the commissure is recessed behind the incisors, not a membrane
            # stretched all the way across the gap between the two lips.
            upper=[P(*v) for v in seam[:2]]
            bottom=[lower(v) for v in seam[:2]]
            inner=tuple((a+b)*.5 for a,b in zip(upper[-1],bottom[-1]))
            inner=(inner[0]-4*sx,inner[1])
            with c.part('mouth_interior',key=('zebra_mouth',view,opening),at=at,
                        degrees=angle,parent='head'):
                c.spline_polygon([P(5,7),*upper,inner,*bottom[::-1]],
                                 '#302528',None,0,steps=5)
                if show_teeth:
                    a,b=bottom
                    c.spline_line([(a[0]+2,a[1]-1),(b[0]-3,b[1]-2)],
                                  '#855558',1.4,steps=5)
        with c.part('jaw',key=('zebra_jaw',view,show_teeth),at=H(hx,hy),degrees=angle+opening,parent='head'):
            if show_teeth:
                # Incisors are rooted in the lower lip and move with it.
                # Draw under the jaw so their bases cannot float in the gap.
                c.poly([J(length-13,18),J(length-12,14.5),J(length-6,15.5),
                        J(length-5,18.5)],self.p.TEETH,None)
            # Dorsal edge is buried inside the head near the hinge and
            # follows the upper lip at the tip. A broad cheek tapers into
            # the lower lip, not a long thin rod with a second muzzle pad.
            jshape((-16,-2),((-8,-9),(5,-6),(15,4)),
                   ((27,11),(length-14,16),(tip,17)),
                   ((length,19),(length-2,23),(length-8,25)),
                   ((length-17,27),(length-27,25),(10,25)),
                   ((-2,25),(-13,20),(-16,8)),
                   ((-18,4),(-18,1),(-16,-2)),fill=self.p.COAT,edge=None)
            if not c.cached:
                with self.clipped_marks(c):
                    for x in range(-14,length-20,5 if self.fine else 8):
                        w=2.4 if self.fine else 4.0
                        self.band(c,[J(x-5,0),J(x-2,9),J(x+1,17),J(x+6,26)],
                                  [w,w,w,w*.55])
                    jshape((length-24,12),((length-16,12),(length-7,14),(tip,17)),
                           ((length+1,19),(length-1,23),(length-7,25)),
                           ((length-15,27),(length-25,22),(length-24,12)),
                           fill=self.p.MUZZLE,edge=None)
                    jshape((length-23,20),((length-16,23),(length-10,24),(length-5,23)),
                           ((length-10,27),(length-20,27),(length-23,20)),
                           fill='#85817a' if self.fine else '#2a282a',edge=None)
            c.spline_line([J(-13,13),J(-5,22),J(10,25),J(length-17,25),
                           J(length-7,25),J(length-3,22)],self.p.INK,1.2,steps=5)
            c.spline_line([J(*p) for p in seam],self.p.INK,.9,steps=5)
        with c.part('head',key=('zebra_head',view,blink,show_teeth),at=at,degrees=angle,parent='neck'):
            if show_teeth:
                # Upper incisors sit immediately behind the fixed lip.
                c.poly([P(length-14,16),P(length-5,16),P(length-5,19.5),
                        P(length-13,20)],self.p.TEETH,None)
            # The upper lip ends at the same rest seam as the lower lip.
            # Only the outer skull contour is outlined, not the overlapping
            # cheek / mandible construction boundary.
            shape((-23,-10),((-26,-25),(-10,-32),(6,-27)),
                  ((17,-25),(22,-14),(30,-6)),
                  ((37,0),(length-8,3),(length-2,9)),
                  ((length+2,12),(length+1,16),(tip,17)),
                  ((length-9,19),(length-17,17),corner),
                  ((18,12),(10,19),(0,19)),
                  ((-10,19),(-21,11),(-23,-10)),fill=self.p.COAT,edge=None)
            self.coat_marks(c,'head',view)
            shape((length-21,4),((length-12,3),(length-5,6),(length-2,9)),
                  ((length+2,12),(length+1,16),(tip,17)),
                  ((length-9,19),(length-17,17),corner),
                  ((length-29,10),(length-25,5),(length-21,4)),
                  fill=self.p.MUZZLE,edge=None)
            c.spline_line([P(-21,5),P(-23,-10),P(-19,-24),P(0,-28),
                           P(13,-23),P(24,-13),P(33,-3),P(length-9,4),
                           P(length-2,9),P(length,14),P(tip,17)],self.p.INK,1.35,steps=5)
            c.oval(P(length-8,10),4.3*sx,3.2,self.p.INK,None,angle=-18)
            c.spline_line([P(length-14,7),P(length-9,6),P(length-4,8)],
                          '#d6d1c6' if self.fine else '#77716e',1.15,steps=4)
            c.spline_line([P(*p) for p in seam],self.p.INK,1.05,steps=5)
            # Small warm orbital plane preserves eye readability without
            # interrupting the facial pattern with a giant unstriped patch.
            if q:
                self.eye(c,*P(-15,-10),rx=2.7,ry=2.6,angle=-10,blink=blink)
            self.eye(c,*P(5,-11),rx=5.7,ry=3.9,angle=8,blink=blink)
            self.forelock(c,view)

    def face_blaze(self):
        return False

    def eye(self,c,x,y,*,rx,ry,angle=0.,blink=False):
        if not blink:
            # A dark almond with a small, warm orbital highlight; no pale
            # goggle ring. The eye remains legible on the dense coat.
            c.spline_polygon([(x-rx-1.5,y-.3),(x-rx*.55,y-ry-1.5),
                              (x+rx*.4,y-ry-1.0),(x+rx+1.,y-.5),
                              (x+rx*.4,y+ry*.75),(x-rx*.55,y+ry*.6)],
                              '#b0a396' if self.fine else '#a99a89',None,0,steps=6)
        super().eye(c,x,y,rx=rx,ry=ry,angle=angle,blink=blink)

    def forelock(self,c,view):
        # Short striped crest at the poll, not a lock over the eye.
        if view=='front':
            c.spline_polygon([(-5,-23),(-5,-31),(-2,-37),(1,-40),(4,-32),(6,-25),(2,-20),(-2,-20)], self.p.MANE,self.p.INK,.9,steps=5)
            c.line([(0,-36),(1,-26)],self.p.LIGHT,1.2)
        else:
            c.spline_polygon([(-16,-23),(-14,-29),(-10,-32),(-6,-31),(-3,-34),(1,-30),(3,-25),(0,-21),(-7,-21)],self.p.MANE,self.p.INK,.9,steps=5)
            c.line([(-10,-30),(-7,-23)],self.p.LIGHT,1.8)
            c.line([(-3,-30),(-1,-24)],self.p.LIGHT,1.4)

    def neck_mane(self,c,base,pitch,view,sway):
        # Head-on the dorsal crest is hidden by the neck. Only the short
        # poll tuft, authored in forelock(), should show between the ears.
        if view=='front':
            return
        with c.part('mane_0',key=('zebra_crest',view),at=base,degrees=pitch,
                    parent='neck',scale_y=self.posture.neck_length):
            # Use the same dorsal curve as the zebra neck. Draw a compact
            # erect brush, tapering naturally toward the withers.
            roots,_=self.neck_profile(view)
            outer=[]
            for j,(x,y) in enumerate(roots):
                t=j/(len(roots)-1)
                ax,ay=roots[max(0,j-1)]
                bx,by=roots[min(len(roots)-1,j+1)]
                d=max(.01,math.hypot(bx-ax,by-ay))
                h=(15.5 if self.fine else 12.5)*(1-t**1.65)+2
                h*=1+.085*math.sin(j*2.8)
                outer.append((x-(by-ay)*h/d,y+(bx-ax)*h/d))
            c.poly(roots+outer[::-1],self.p.MANE,self.p.INK,.95)
            for j in range(1,len(roots)-1,2 if self.fine else 3):
                x,y=roots[j];u,v=outer[j]
                self.band(c,[(x,y),(x+(u-x)*.48,y+(v-y)*.48),(u,v)],
                          [1.8 if self.fine else 3.0,2.0 if self.fine else 3.4,1.6],self.p.LIGHT)
            # Individual hair tips break up the silhouette without adding a
            # second disconnected mane layer.
            for j in range(2,len(roots)-2):
                x,y=roots[j];u,v=outer[j]
                c.line([(u+(x-u)*.22,v+(y-v)*.22),(u+(u-x)*.12,v+(v-y)*.12)],
                       self.p.MANE,.7)

    def ear(self,c,name,at,angle,near,front):
        with c.part(name,key=('zebra_ear',near,front),at=at,degrees=angle-13,parent='head'):
            if self.fine:
                outer=[(-7,6),(-14,-6),(-16,-20),(-13,-31),(-5,-37),(4,-36),(13,-30),(16,-19),(13,-6),(7,6)]
                inner=[(-5,2),(-10,-7),(-12,-20),(-9,-29),(-3,-33),(4,-31),(10,-25),(11,-17),(8,-7),(5,1)]
            else:
                outer=[(-6,6),(-9,-5),(-10,-16),(-5,-28),(0,-31),(5,-26),(9,-14),(8,-3),(5,6)]
                inner=[(-4,1),(-7,-7),(-6,-17),(-3,-25),(1,-26),(5,-21),(6,-12),(5,0)]
            c.spline_polygon(outer,self.p.COAT if near else self.p.FAR,self.p.INK,1.3,steps=5)
            c.spline_polygon(inner,self.p.FIN if near else self.p.SHADE,None,0,steps=5)
            c.spline_line([(-5,-20),(-3,-9),(2,0)],'#998c7f' if near else '#99958b',1.0,steps=5)
            c.spline_line([(-9,-12),(-7,-23),(-3,-29)],self.p.LIGHT,1.2,steps=5)
            # Dark ear backs/edges and pale interior are recognizable at scale.
            c.spline_line([(-7,0),(-10,-10),(-11 if self.fine else -8,-21)],self.p.INK,2.0,steps=4)
            c.spline_polygon([(-7,5),(-7,-3),(-4,-10),(1,-5),(5,1),(5,6)],
                             self.p.MANE,None,0,steps=5)

    def tail(self,c,at,pitch,view,wave,swimming):
        # Thin horse-like tail with a terminal switch; no broad root paddle.
        a=pitch+wave+(24 if swimming else 0)
        c.bind('tail_root',at,degrees=a,parent='torso')
        c.attach('tail_tip','tail_root',offset=(-16,56),degrees=wave*.7)
        with c.part('tail_root',key=('zebra_tail_root',view)):
            self.shape(c,(4,-4),((-13,-9),(-22,1),(-23,17)),((-25,34),(-16,43),(-20,58)),((-17,62),(-11,62),(-12,55)),((-8,39),(-17,29),(-15,15)),((-13,7),(-5,3),(4,4)),((7,2),(7,-1),(4,-4)),fill=self.p.COAT,w=1.3)
            if not c.cached:
                with self.clipped_marks(c):
                    for j in range(7 if self.fine else 4):
                        y=1+j*(8 if self.fine else 14)
                        self.band(c,[(-35,y-5),(-18,y),(-5,y+5)],[3.1 if self.fine else 5.3]*3)
        with c.part('tail_tip',key=('zebra_tail_tip',view)):
            self.shape(c,(3,-7),((-8,-10),(-13,3),(-11,11)),((-11,21),(-19,31),(-21,38)),((-11,37),(-2,29),(1,18)),((8,12),(8,0),(3,-7)),fill=self.p.MANE,w=1.1)
            self.stroke(c,(-3,-2),((-7,8),(-4,17),(-13,30)),color=self.p.MANE_L,width=1.4)

    def limb_marks(self,c,view,near,fore,segment,left,right,length):
        if c.cached:
            return
        # Use the exact limb contour for all three link rasters. Bands extend
        # past the contour and are clipped to its silhouette. This also marks
        # the fetlock/cannon instead of leaving bare white shins.
        fine=self.fine
        color=self.p.INK if near else '#3e3c3d'
        start=min(left[0][1],right[0][1])-2
        stop=max(left[-1][1],right[-1][1])+2
        span=max(abs(x) for x,y in left+right)+2
        # Lambda-shaped bands are prominent on BOTH species' forequarters.
        # Grevy's also has angled hindquarter patterns; plains hind legs use
        # unbranched, sweeping cross-bands.
        chevron=segment=='upper' and (fore or fine)
        step=(6.6 if fine else 11.9) if segment=='upper' else (5.5 if fine else 8.5)
        w=(2.9 if fine else 5.4) if segment=='upper' else (2.45 if fine else 4.0)
        with self.clipped_marks(c):
            y=start
            j=0
            while y<=stop+step:
                if chevron:
                    amp=min(7.,span*.48)
                    if not fore:
                        # Grevy's hind-leg markings wrap the thigh and hock
                        # asymmetrically, with irregular changes of direction.
                        a=amp*(.72 if j%3 else 1.0)
                        knots=[(-span,y+a*.55),(-span*.38,y-a*.25),
                               (span*.15,y-a*.56),(span*.52,y+a*.15),(span,y+a*.65)]
                    else:
                        knots=[(-span,y+amp*.68),(-span*.40,y+amp*.22),
                               (.7,y-amp*.70),(span*.48,y+.08*amp),(span,y+amp*.68)]
                else:
                    amp=span*(.16 if fine else .28) if fore else span*.32
                    knots=[(-span,y-amp),(-span*.45,y-amp*.3),(0,y+amp*.32),(span*.5,y+amp*.55),(span,y+amp*.25)]
                self.band(c,knots,[w*.88,w,w*1.06,w,w*.85],color)
                y+=step*(1+.10*math.sin(j*1.9));j+=1
