"""Zebra pelage and crest anatomy on the common articulated equine rig.

The coat is drawn in each part's own frame. Broad tapered bands wrap the
barrel, neck, and rump; limb-local chevrons bend with the bones. No per-pose
marking rasters or separate locomotion implementation are necessary.
"""
from __future__ import annotations

import math
from contextlib import contextmanager
from dataclasses import replace

from PIL import ImageChops

from ...authoring.common_draw import Canvas
from ...core.curves import catmull_rom_path
from ._equine_family import EquineArt, LAND_POSTURE, Palette


PALETTES = {
    'grevys_zebra': Palette(
        '#151516', '#f1f0ea', '#fffdf6', '#d3d0c8', '#b4b1ab', '#ffffff',
        '#aaa7a2', '#151516', '#3b3d40', '#241f21', '#111111', '#47484a',
        '#7b7c80', '#dcc7b7', '#846345', '#362220', '#fbf6e8',
    ),
    'plains_zebra': Palette(
        '#171718', '#f4f2eb', '#fffef9', '#d0ccc2', '#aeaaa1', '#ffffff',
        '#353236', '#171718', '#36383b', '#282322', '#111111', '#505154',
        '#828488', '#d5c1af', '#765039', '#3b241f', '#f9f4e4',
    ),
}


class ZebraArt(EquineArt):
    def __init__(self, species: str):
        self.kind = species
        self.fine = species == 'grevys_zebra'
        posture = replace(LAND_POSTURE, body_y=-6., neck_pitch=21., head_pitch=17.,
                          fore_scale=1.045, hind_scale=.99, shoulder=.85,
                          barrel_span=1.22, neck_length=.88) if self.fine else replace(
                              LAND_POSTURE, body_y=1., neck_pitch=25., head_pitch=13.,
                              fore_scale=.975, hind_scale=.92, shoulder=1.05,
                              barrel_span=1.20, neck_length=.82)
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
            {'torso':self.torso_marks,'neck':self.neck_marks,'head':self.head_marks,'jaw':self.jaw_marks}[region](c,view)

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
        # Rump bands wrap in a fan. Grevy's rear has many close, angular bands;
        # the plains zebra has broad sweeps around the croup and thighs.
        if fine:
            for j in range(10):
                y=-51+j*8.4
                B([(-79,y-5),(-65,y-1),(-54,y+7),(-47,y+18),(-39,y+25)], [4.5,4.7,4.1,3.8,2.6])
            for j,x in enumerate(range(-37,42,7)):
                tip=27-2.5*math.cos(j*.8)
                B([(x-9,-53),(x-4,-28),(x+1,-5),(x+5,13),(x+4,tip)], [4.7,4.7,4.5,3.8,.3])
            # A few convergent branches at the flank break mechanical spacing.
            B([(-25,-20),(-24,-6),(-22,7),(-21,15)],[1.2,1.9,2.2,.3])
            B([(27,-29),(31,-15),(32,4),(31,15)],[2.,2.6,2.,.25])
        else:
            for j in range(5):
                y=-56+j*20
                B([(-81,y-10),(-63,y-1),(-47,y+12),(-34,y+30)], [11.,12.6,11.6,9.5])
            for j,x in enumerate((-29,-9,12,33,54)):
                B([(x-11,-55),(x-6,-24),(x+2,1),(x+7,25),(x+4,47)], [11.8,12.2,11.9,10.6,9.2])
                if j in (0,1,3):
                    B([(x-17,-37),(x-13,-16),(x-9,6),(x-5,28),(x-4,39)], [1.4,2.1,2.0,1.7,.4], '#827e78')
        # Transition from the barrel into the foreground shoulder. The
        # separate upper-arm raster owns the nested lambda bands, so there
        # are no overlapping fans painted on top of one another.
        for j in range(3 if fine else 2):
            x=40+j*(7 if fine else 13)
            w=4.2 if fine else 9.5
            B([(x-9,-48),(x-4,-20),(x+4,3),(x+1,25),(x-3,39)], [w,w,w,w*.8,w*.4])

    def neck_marks(self, c, view):
        fine = self.fine
        n=12 if fine else 8
        step=8.8 if fine else 13.7
        if view=='front':
            for j in range(n):
                y=-83+j*step
                w=4.1 if fine else 7.8
                self.band(c,[(-38,y-9),(-17,y+2),(0,y+10),(17,y+2),(38,y-9)], [w]*5)
            return
        # The coat follows the long axis of the neck in cross-section, with
        # the lines bending toward the throat, not parallel vertical bars.
        for j in range(n):
            y=-82+j*step
            dx=18 if view=='side' else 12
            w=4.9 if fine else 8.5
            self.band(c,[(-39,y-15),(-12+dx*(1-j/n),y-7),(3,y+5),(17,y+13),(41,y+14)], [w,w,w*1.05,w,w*.8])

    def head_marks(self, c, view):
        fine=self.fine
        if view=='front':
            for j in range(5 if fine else 4):
                x=2.5+j*(3.5 if fine else 4.4)
                for sign in (-1,1):
                    a=sign*x
                    w=2.0 if fine else 2.6
                    self.band(c,[(a*.45,-31),(a,-20),(a*1.1,-10),(a*.84,1),(a*.52,20)], [w,w,w,w,.3])
            for sign in (-1,1):
                for j in range(5 if fine else 3):
                    y=-10+j*(6.4 if fine else 10.)
                    w=2.6 if fine else 4.4
                    self.band(c,[(sign*26,y-4),(sign*17,y+1),(sign*11,y+6)], [w,w,w*.7])
            c.oval((0,29),18,10,self.p.MUZZLE,self.p.INK,.8)
            return
        end=39 if view=='quarter' else 52
        # Forehead bands converge along the bridge; cheek bands curve
        # under the eye, rather than crossing the forehead like a grid.
        for j in range(7 if fine else 5):
            x=-15+j*(4.8 if fine else 7.)
            w=2.4 if fine else 3.8
            self.band(c,[(x,-36),(x+2,-25),(x+5,-16),
                         (x+10,-8),(min(end-10,x+15),-1)], [w,w,w,w,.45])
        for j in range(5 if fine else 3):
            y=-7+j*(5.8 if fine else 10.4)
            w=2.8 if fine else 4.9
            self.band(c,[(-26,y-7),(-16,y-3),(-7,y+2),
                         (5,y+1),(end-11,y+8)], [w,w,w,w,w*.55])
        # A few thin, oblique nasal bands run into the muzzle patch.
        for j in range(4 if fine else 2):
            x=19+j*(6.7 if fine else 13.0)
            self.band(c,[(x,-15),(x+2,-4),(x+4,7),(x+8,18)],
                      [2.2 if fine else 3.8]*4)
        # Zebra muzzle is a compact patch, not the domestic horse blaze.
        self.shape(c,(end-14,9),((end-7,8),(end+1,9),(end+4,14)),((end+7,23),(end+1,29),(end-10,28)),((end-18,28),(end-22,22),(end-20,17)),((end-18,13),(end-16,10),(end-14,9)),fill=self.p.MUZZLE,edge=None)

    def jaw_marks(self,c,view):
        if view=='front':
            return
        end=30 if view=='quarter' else 43
        for x in range(-14,end-3,7 if self.fine else 12):
            w=3.0 if self.fine else 5.8
            self.band(c,[(x-4,-11),(x,-1),(x+6,10),(x+13,31)], [w,w,w,w*.8])
        self.band(c,[(end-4,4),(end-2,17),(end-7,30)], [15.,18.,14.],self.p.MUZZLE)

    def face_blaze(self):
        return False

    def eye(self,c,x,y,*,rx,ry,angle=0.,blink=False):
        if not blink:
            # Eye socket is a pale almond amid the cheek stripes, not a
            # ring of white sclera. The dark eye fills almost all of it.
            c.spline_polygon([(x-rx-1.6,y-.2),(x-rx*.5,y-ry-1.3),
                              (x+rx*.4,y-ry-1.1),(x+rx+1.1,y-.3),
                              (x+rx*.5,y+ry*.65),(x-rx*.5,y+ry*.65)],
                              '#c9bdb0',None,0,steps=6)
        super().eye(c,x,y,rx=rx,ry=ry,angle=angle,blink=blink)

    def forelock(self,c,view):
        # Short striped crest at the poll, not a lock over the eye.
        if view=='front':
            c.spline_polygon([(-5,-23),(-5,-31),(-2,-37),(1,-40),(4,-32),(6,-25),(2,-20),(-2,-20)], self.p.MANE,self.p.INK,.9,steps=5)
            c.line([(0,-36),(1,-26)],self.p.LIGHT,1.2)
        else:
            c.spline_polygon([(-16,-23),(-15,-30),(-10,-35),(-6,-34),(-3,-38),(2,-33),(4,-25),(0,-20),(-7,-21)],self.p.MANE,self.p.INK,.9,steps=5)
            c.line([(-10,-33),(-7,-23)],self.p.LIGHT,1.8)
            c.line([(-3,-33),(-1,-24)],self.p.LIGHT,1.4)

    def neck_mane(self,c,base,pitch,view,sway):
        # Head-on the dorsal crest is hidden by the neck. Only the short
        # poll tuft, authored in forelock(), should show between the ears.
        if view=='front':
            return
        with c.part('mane_0',key=('zebra_crest',view),at=base,degrees=pitch,
                    parent='neck',scale_y=self.posture.neck_length):
            topx=12 if view=='quarter' else 18
            roots=catmull_rom_path([(topx-14,-80),(topx-23,-65),(-22,-48),
                                    (-27,-30),(-29,-13),(-23,1)],closed=False,steps=4)
            outer=[]
            for j,(x,y) in enumerate(roots):
                t=j/(len(roots)-1)
                height=(19.0 if self.fine else 15.5)*math.sin(math.pi*(.18+.82*t))
                h=max(1.,height*(1.+.10*((j%3)-1)))
                outer.append((x-h*.85,y-h*.62))
            c.poly(roots+outer[::-1],self.p.MANE,self.p.INK,1.1)
            # Hair stripes follow the coat into the crest. The pale bands
            # are finer on Grevy's than on plains zebra.
            for j in range(1,len(roots)-1,2 if self.fine else 3):
                x,y=roots[j];u,v=outer[j]
                self.band(c,[(x-1,y),(x+(u-x)*.52,y+(v-y)*.52),(u+.8,v+.7)],
                          [1.5 if self.fine else 2.7,1.9 if self.fine else 3.3,1.2],self.p.LIGHT)

    def ear(self,c,name,at,angle,near,front):
        with c.part(name,key=('zebra_ear',near,front),at=at,degrees=angle-13,parent='head'):
            if self.fine:
                outer=[(-7,6),(-13,-6),(-14,-18),(-10,-29),(-3,-34),(4,-32),(11,-23),(13,-12),(10,0),(6,6)]
                inner=[(-5,2),(-9,-6),(-10,-17),(-7,-26),(-2,-29),(4,-27),(8,-19),(8,-10),(5,1)]
            else:
                outer=[(-7,6),(-10,-6),(-10,-18),(-5,-29),(0,-31),(6,-26),(10,-15),(9,-4),(5,6)]
                inner=[(-4,1),(-7,-7),(-6,-17),(-3,-25),(1,-26),(5,-21),(6,-12),(5,0)]
            c.spline_polygon(outer,self.p.COAT if near else self.p.FAR,self.p.INK,1.3,steps=5)
            c.spline_polygon(inner,self.p.FIN if near else self.p.SHADE,None,0,steps=5)
            c.spline_line([(-5,-18),(-3,-7),(2,0)],self.p.SHADE,1.4,steps=5)
            c.spline_line([(-9,-12),(-7,-23),(-3,-29)],self.p.LIGHT,1.2,steps=5)
            # Dark ear backs/edges and pale interior are recognizable at scale.
            c.spline_line([(-7,0),(-10,-10),(-10,-21)],self.p.INK,2.3,steps=4)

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
        color=self.p.INK if near else '#48454a'
        start=min(left[0][1],right[0][1])-2
        stop=max(left[-1][1],right[-1][1])+2
        span=max(abs(x) for x,y in left+right)+2
        # Lambda-shaped bands are prominent on BOTH species' forequarters.
        # Grevy's also has angled hindquarter patterns; plains hind legs use
        # unbranched, sweeping cross-bands.
        chevron=fine or (fore and segment=='upper')
        step=(7.0 if fine else 12.2) if segment=='upper' else (5.4 if fine else 8.8)
        w=(2.9 if fine else 5.6) if segment=='upper' else (2.55 if fine else 4.3)
        with self.clipped_marks(c):
            y=start
            j=0
            while y<=stop+step:
                if chevron:
                    amp=(min(10.,span*.75) if segment=='upper' else min(4.6,span*.52))
                    if segment=='cannon': amp*=.6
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
                    amp=span*.37 if fore else span*.26
                    knots=[(-span,y-amp),(-span*.45,y-amp*.3),(0,y+amp*.32),(span*.5,y+amp*.55),(span,y+amp*.25)]
                self.band(c,knots,[w*.88,w,w*1.06,w,w*.85],color)
                y+=step;j+=1
