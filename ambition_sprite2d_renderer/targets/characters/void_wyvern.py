"""Void Wyvern: new paint over the existing WyvernArt locomotion rig.

The base class owns every pose, joint, animation row, hitbox and timing.
Only the local part artwork changes. The original target is untouched.
"""
from __future__ import annotations

import math
from PIL import Image, ImageChops, ImageFilter

from ...authoring import rigdoc
from ...authoring.rig import add, direction_degrees as angle, lerp, rotate_point as rot, sub
from ._dragon_family import WingedDragonPalette, shape, line
from ._dragon_variants import WyvernArt, WING_LENGTHS
from ...authoring.skeleton import two_bone_ik_points
from ._rat_parts import limb_segment

BLACK = '#050505'
DEEP = '#101010'
DARK = '#202020'
MID = '#414141'
SILVER = '#929292'
EDGE = '#d5d5d5'
WHITE = '#ffffff'
VOID = WingedDragonPalette(ink='#333333', skin='#141414', light='#b8b8b8', shade='#303030',
                          far='#181818', far_light='#808080', belly='#252525', belly_dark='#414141',
                          horn='#eeeeee', horn_dark='#161616', eye=WHITE,
                          membrane=BLACK, membrane_light=EDGE, membrane_dark=DARK)


def rim(c, pts, width=1.25, bright=True):
    """White core with a small achromatic halo, within the part raster."""
    line(c, pts, (175,175,175,70), width+4.0)
    line(c, pts, (225,225,225,120), width+1.7)
    line(c, pts, WHITE if bright else SILVER, width)


def halo(c,radius=2.1,strength=.55):
    """Glow from bright authored contours only, on a transparent raster."""
    im=c.local.image
    light=im.convert('L').point(lambda x:max(0,round((x-135)*255/120)))
    light=ImageChops.multiply(light,im.getchannel('A'))
    light=light.filter(ImageFilter.GaussianBlur(radius*c.s)).point(lambda a:round(a*strength))
    under=Image.new('RGBA',im.size,(255,255,255,0))
    under.putalpha(light)
    under.alpha_composite(im)
    c.local.image=under


def aperture(c, at, rx, ry, tilt=0., bright=True):
    """A black inclusion edged in white, not a painted dragon scale."""
    c.oval(at, rx+1.5, ry+1.5, '#606060', None, angle=tilt)
    c.oval(at, rx, ry, BLACK, WHITE if bright else SILVER, .95, tilt)


def window(c, at, rx, ry, tilt=0.):
    """Perforated wing membrane with an actual transparent interior."""
    c.oval(at, rx+1.4, ry+1.4, MID, None, angle=tilt)
    c.oval(at, rx, ry, (0,0,0,0), EDGE, 1.05, tilt)


class VoidWyvernArt(WyvernArt):
    TARGET_NAME = 'void_wyvern'
    DISPLAY_NAME = 'Void Wyvern'

    def __init__(self):
        super().__init__()
        self.p = VOID
        traits = [*self.ACTOR_METADATA['body']['traits'], 'void']
        self.ACTOR_METADATA['body']['traits'] = traits
        self.ACTOR_METADATA['tags'] = traits
        self.ACTOR_METADATA['authoring_description'] = (
            'An achromatic Void predator with a tapered luminous mask, scythe-shaped wing organs, '
            'perforated membranes and flowing black axial segments. Uses the unmodified WyvernArt rig.')
        self.ACTOR_METADATA['gameplay_description'] = (
            'Uses the wyvern locomotion and attack animations: wing-knuckle walking, flight and a descending bite.')

    def render_frame(self,row,index,count):
        if row != 'turnaround':
            return super().render_frame(row,index,count)
        # The five static facing poses are stepped, not tweened. Their
        # projected wing overlaps are reduced together as one raster;
        # all actual locomotion and action rows remain articulated.
        view='front' if index==2 else 'quarter' if index in (1,3) else 'side'
        im=self.scene('idle',0,12,view)._render(ground_lock=False,raster_input=True)
        if index<2:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        out=Image.new('RGBA',self.FRAME_SIZE)
        rigdoc.composite_layer(out,im,name='turnaround_body')
        return out

    def scales(self, c, points, radius, shadow=None, light=None):
        # No repetitive dragon scales on the skin. Narrow specular veins
        # on the inherited hind-leg paint preserve its joint silhouette.
        return

    def spine(self,c,x,y,height,width):
        # Curved organic fins rather than triangular dragon spines.
        pts=[(x-width,y+4),(x-width*.65,y-height*.55),
             (x-width*.78,y-height*.98),(x-width*2.04,y-height*1.22),
             (x-width*.04,y-height*1.06),(x+width*.69,y-height*.57),(x+width,y+3)]
        shape(c,pts,BLACK,DARK,1.)
        rim(c,pts[1:5],.85)

    def axial(self,c,name,a,b,first,last,parent,tail=False):
        length=round(math.dist(a,b),4)
        overlap=min(first*.48,9.)
        R=lambda t:lerp(first,last,t)
        with c.part(name,at=a,degrees=angle(a,b),parent=parent,
                    key=('void_axial',name,length,first,last,tail)):
            if c.cached:return
            # The overlap retains continuous skin across the original joints.
            shape(c,[(-overlap,-first*.58),(0,-first),(length*.47,-R(.47)),
                     (length,-last),(length+overlap,-last*.58),(length+overlap,last*.58),
                     (length,last),(length*.48,R(.48)),(0,first),(-overlap,first*.6)],BLACK,DARK,1.4)
            shape(c,[(-overlap*.4,-first*.43),(0,-first*.84),(length*.50,-R(.5)*.86),
                     (length,-last*.72),(length+overlap*.4,-last*.29),(length*.53,-R(.53)*.25),(0,-first*.12)],DARK)
            shape(c,[(0,first*.61),(length*.53,R(.53)*.75),(length,last*.50),
                     (length+overlap*.4,last*.25),(length*.56,R(.56)*.40),(0,first*.28)],MID)
            rim(c,[(0,-first*.83),(length*.48,-R(.48)*.87),(length,-last*.79)],max(.55,min(1.3,first*.1)))
            if name in ('tail_1','tail_4','neck_0'):
                aperture(c,(length*.51,0),min(10.,length*.27),first*.30,tilt=-15.)
            elif first>4.:
                rim(c,[(length*.07,first*.32),(length*.31,first*.53),(length*.76,last*.17)],.85)
            halo(c,1.5,.42)

    def torso(self,c,root,pitch,view):
        with c.part('torso',at=root,degrees=pitch,key=('void_torso',view)):
            if c.cached:return
            if view=='front':
                outline=[(-43,-30),(-24,-46),(0,-52),(24,-46),(43,-30),(46,-7),
                         (32,27),(12,40),(0,43),(-12,40),(-32,27),(-46,-7)]
                shape(c,outline,BLACK,DARK,1.6)
                for s in (-1,1):
                    shape(c,[(s*7,-41),(s*27,-39),(s*39,-24),(s*36,-1),(s*18,19),(s*13,-5)],DARK)
                    rim(c,[(s*10,-42),(s*29,-35),(s*40,-19),(s*35,0),(s*24,16)],1.8)
                    aperture(c,(s*24,-17),7,12,s*18)
                shape(c,[(0,-28),(12,-11),(8,20),(0,34),(-8,20),(-12,-11)],MID)
                rim(c,[(0,-25),(0,-4),(0,21)],1.1)
                return
            q=view=='quarter';back=-60 if q else -78;fore=53 if q else 67
            # Swept-back dorsal wisps are rooted in the torso and never alter joints.
            for x,y,h in [(-40,-30,20),(-9,-40,31),(22,-45,35),(43,-43,19)]:
                self.spine(c,x,y,h,13)
            shape(c,[(back,-9),(back+5,-25),(back+22,-33),(-14,-40),(19,-48),
                     (fore-14,-46),(fore,-26),(fore+4,-4),(fore-2,19),(29,34),(-15,30),
                     (back+20,24),(back,12)],BLACK,DARK,1.7)
            shape(c,[(back+4,-19),(back+22,-29),(-10,-35),(19,-44),(fore-17,-40),
                     (fore-3,-25),(fore-14,-15),(15,-19),(-10,-12),(back+15,-8)],DARK)
            shape(c,[(back+13,8),(-24,17),(10,13),(fore-3,1),(fore-8,21),
                     (28,30),(-15,26),(back+19,21)],MID)
            shape(c,[(back+10,-2),(-32,-8),(-8,6),(22,-4),(fore-9,-20),(fore-8,-5),
                     (20,9),(-12,12),(-35,4)],DEEP)
            rim(c,[(back+9,-23),(back+25,-30),(-12,-37),(18,-44),(fore-16,-41)],1.7)
            rim(c,[(back+12,16),(-26,21),(11,19),(fore-12,10)],1.)
            for x,y,rx,ry,tilt in [(-39,-8,10,5,-12),(3,-21,12,7,-25),(35,0,9,5,-33)]:
                aperture(c,(x,y),rx,ry,tilt)
            rim(c,[(-31,-10),(-21,-20),(-10,-22)],.85)
            rim(c,[(13,-18),(21,-10),(26,-1)],.85)
            halo(c,2.2,.52)

    def leg(self,c,name,hip,foot,fore,near,view,pitch):
        """Original DragonArt.leg joint solution, with new local paint."""
        offset=rot((0. if view=='front' else 6.,11.),pitch)
        goal=sub(foot,offset)
        bend=(-1. if fore else 1.) if view!='front' else (-1. if near else 1.)
        if view=='front':upper,lower=(30.,26.) if fore else (23.,21.)
        else:upper,lower=(53.,49.) if fore else (55.,50.)
        knee,ankle=two_bone_ik_points(hip,goal,upper,lower,bend=bend,extension_margin=.8)
        toe=add(ankle,offset)
        shadow=not near and view!='front'
        width=(16. if fore else 22.)*(.84 if shadow else 1.)
        with c.part(name+'_paw',at=toe,degrees=pitch,parent=name+'_wrist',key=('void_paw',view,shadow)):
            if not c.cached:
                if view=='front':
                    points=[(-13,-6),(-9,-12),(9,-12),(13,-6),(15,3),(0,7),(-15,3)]; toes=(-9,0,9)
                else:
                    points=[(-13,-5),(-7,-12),(4,-10),(14,-6),(19,1),(13,7),(-9,6)]; toes=(2,9,16)
                shape(c,points,BLACK,MID,1.25)
                for x in toes:
                    shape(c,[(x-3,1),(x+3,1),(x+6,4),(x+5,7),(x+1,10),(x+1,5)],EDGE,DARK,.6)
                rim(c,[(-9,-5),(-3,-8),(6,-6)],1.3,not shadow)
                halo(c,1.35,.4)
        def marks(c,left,right,L):
            def sample(t,f):
                j=min(len(left)-1,round(t*(len(left)-1)));return (lerp(left[j][0],right[j][0],f),lerp(left[j][1],right[j][1],f))
            shape(c,[sample(.08,.28),sample(.40,.10),sample(.81,.24),sample(.94,.5),sample(.68,.57),sample(.25,.54)],DARK)
            rim(c,[sample(.12,.16),sample(.39,.19),sample(.72,.28),sample(.89,.43)],1.1,not shadow)
        for label,a,b,first,last,parent in (('wrist',ankle,toe,7.,6.,name+'_lower'),
                ('lower',knee,ankle,width*.65,7.,name+'_upper'),
                ('upper',hip,knee,width,width*.68,'torso')):
            limb_segment(c,f'{name}_{label}',a,b,first,last,BLACK,MID,'#3a3a3a',parent=parent,markings=marks,mark_key=('void',shadow))

    def wing_chain(self,c,name,shoulder,elbow,wrist,fan_angle,spread,far,view,knuckle_angle):
        """Same shoulder/elbow/wrist and fan transforms as WyvernArt.

        Replace conventional ribs with two curved scythes and cutout web.
        All joints and planted contacts come from the inherited wing_pose.
        """
        shadow=far and view!='front'
        L1,L2=WING_LENGTHS
        span=math.dist(shoulder,wrist)
        chord_angle=angle(shoulder,wrist)-90.
        local=rot(sub(elbow,shoulder),-chord_angle)
        bucket=min(128.,max(12.,4.*round(span/4.)))
        elbow_y=(L1*L1-L2*L2+bucket*bucket)/(2*bucket)
        elbow_x=math.copysign(math.sqrt(max(0.,L1*L1-elbow_y*elbow_y)),local[0])
        sign=1 if elbow_x>=0 else -1
        with c.part(name+'_web',at=shoulder,degrees=chord_angle,scale_y=span/bucket,
                    parent='torso',key=('void_web',bucket,sign,shadow)):
            if not c.cached:
                # Thin curved strip leaves a distinct negative space at the elbow.
                shape(c,[(0.,0.),(elbow_x,elbow_y),(0.,bucket),(-sign*10.,bucket*.76),
                         (elbow_x*.28,bucket*.43),(-sign*17.,bucket*.22)],DEEP,DARK,1.2)
                rim(c,[(0.,2.),(elbow_x*.77,elbow_y*.94),(0.,bucket*.94)],1.25,not shadow)
        for label,a,b,L,r0,r1,parent in ((name+'_upper',shoulder,elbow,L1,9.,6.5,'torso'),
                (name+'_lower',elbow,wrist,L2,6.5,4.6,name+'_upper')):
            with c.part(label,at=a,degrees=angle(a,b),parent=parent,
                        key=('void_wing_bone',label.endswith('upper'),shadow)):
                if c.cached:continue
                shape(c,[(-7,-r0*.7),(0,-r0),(L*.35,-r0*.92),(L*.69,-r1*1.1),(L,-r1),
                         (L+4,-r1*.6),(L+4,r1*.6),(L,r1),(L*.48,(r0+r1)*.5),(0,r0),(-7,r0*.7)],BLACK,MID,1.1)
                shape(c,[(0,-r0*.75),(L*.45,-r0*.68),(L,-r1*.68),(L*.76,0),(L*.24,1)],DARK)
                rim(c,[(0,-r0*.72),(L*.45,-r0*.76),(L,-r1*.62)],1.7,not shadow)
                rim(c,[(L*.22,r0*.38),(L*.44,r0*.54),(L*.77,r1*.35)],.85,not shadow)
                halo(c,1.65,.4)
        with c.part(name+'_fan',at=wrist,degrees=fan_angle,scale_y=spread,parent=name+'_lower',
                    key=('void_scythe_fan',shadow)):
            if not c.cached:
                # Main scythe: a long, hooked crescent, with no finger spokes.
                # The local footprint stays inside the native fan's extent.
                outer=[(0,0),(16,-18),(48,-37),(91,-44),(133,-39),(162,-22),(178,8),
                       (171,33),(155,47),(159,23),(146,8),(122,3),(94,12),(76,30),(51,41),(21,34),(-5,17)]
                shape(c,outer,BLACK,'#aaaaaa' if not shadow else '#808080',1.25)
                shape(c,[(6,-4),(35,-26),(73,-38),(111,-39),(145,-28),(166,-8),(173,12),
                         (156,-4),(134,-14),(105,-19),(73,-13),(39,1),(16,14)],DARK)
                shape(c,[(18,-15),(54,-34),(95,-43),(135,-36),(164,-15),(178,8),
                         (170,29),(168,4),(150,-15),(123,-28),(90,-30),(54,-24)],'#aaaaaa' if not shadow else '#808080')
                rim(c,[(18,-15),(54,-34),(95,-43),(135,-36),(164,-15),(177,8),(171,29)],1.6,False)
                # Second, shorter blade curls back below the first, rather
                # than reading as a second set of conventional wing fingers.
                shape(c,[(0,6),(28,22),(66,26),(105,20),(138,29),(151,55),(139,80),(108,99),
                         (75,99),(53,85),(82,88),(109,73),(117,55),(99,46),(72,48),(43,53),(15,38),(-6,19)],BLACK,'#8a8a8a',1.2)
                shape(c,[(33,28),(72,29),(108,24),(137,34),(148,55),(138,77),(110,94),
                         (80,96),(107,83),(124,64),(126,49),(109,37),(72,39)],MID)
                rim(c,[(105,21),(136,30),(150,55),(138,80),(109,98),(77,99)],1.35,False)
                # Three genuine apertures in the fleshy scythes. No decorative
                # loops outside the wing that could misread as hitboxes.
                window(c,(61,-11),14,7,-22)
                window(c,(111,-18),13,6,13)
                window(c,(114,36),10,5,18)
                rim(c,[(5,8),(31,14),(58,6),(85,-9)],1.2,False)
                rim(c,[(16,29),(44,43),(72,43)],.8,False)
                halo(c,2.4,.70)
                # The thin folded edge is projected to less than a pixel.
                # A soft optical fringe avoids hard subpixel aliases.
                c.local.image=c.local.image.filter(ImageFilter.GaussianBlur(.36*c.s))
        with c.part(name+'_knuckle',at=wrist,degrees=knuckle_angle,parent=name+'_lower',
                    key=('void_knuckle',shadow,view)):
            if not c.cached:
                shape(c,[(-8,-6),(-10,1),(-4,7),(4,8),(12,5),(15,-1),(8,-6)],BLACK,MID,1.3)
                # Keep the original knuckle contact height; claws extend
                # forward, not downward into the floor.
                for x in (2,9):
                    shape(c,[(x-4,2),(x+2,2),(x+6,5),(x+4,9),(x+1,11),(x+1,6)],EDGE,DARK,.65)
                rim(c,[(-5,-4),(1,-5),(7,-3)],1.15,not shadow)

    def head(self,c,at,degrees,view,jaw,blink,parent):
        front=view=='front'; q=view=='quarter'
        reach=31. if q else 44.
        jaw_at=add(at,rot((0.,9.) if front else (-5.,9.),degrees))
        # Moving mandible shares the original jaw pivot and rotation.
        with c.part('head_jaw',at=jaw_at,degrees=degrees+jaw*(.25 if front else 1.),
                    parent='head',key=('void_jaw',view)):
            if not c.cached:
                if front:
                    shape(c,[(-20,-5),(-17,9),(-8,19),(0,23),(8,19),(17,9),(20,-5)],BLACK,EDGE,1.15)
                    for x in (-13,13):c.poly([(x-3,1),(x+3,1),(x,10)],WHITE,None)
                else:
                    shape(c,[(-18,-6),(2,-7),(reach-5,-5),(reach,1),(reach-7,10),(2,15),(-17,9)],BLACK,SILVER,1.2)
                    rim(c,[(4,13),(reach-9,9),(reach-1,2)],1.05)
                    for x in (13,26):c.poly([(x-3,2),(x+3,2),(x+1,-5)],EDGE,None)
        with c.part('head',at=at,degrees=degrees,parent=parent,key=('void_mask',view,blink)):
            if c.cached:return
            if front:
                for s in (-1,1):
                    shape(c,[(s*12,-19),(s*21,-37),(s*18,-47),(s*32,-35),(s*34,-20),(s*29,-5)],BLACK,SILVER,1.1)
                    rim(c,[(s*19,-44),(s*29,-33),(s*32,-18)],1.15)
                shape(c,[(-29,-14),(-16,-29),(0,-25),(16,-29),(29,-14),(28,2),(15,13),(0,20),(-15,13),(-28,2)],BLACK,EDGE,1.2)
                shape(c,[(-18,-20),(0,-29),(18,-20),(14,-5),(8,6),(0,18),(-8,6),(-14,-5)],EDGE,SILVER,.8)
                shape(c,[(-8,-20),(0,-26),(8,-20),(5,-4),(0,6),(-5,-4)],WHITE)
                for s in (-1,1):
                    self._eye(c,(s*19,-8),-s*25,blink)
                self._maw(c,(0,10),6.7,9.8,0.)
                halo(c,2.8,.65)
                return
            # No snout scales, nostrils, or horns: a tapered porcelain-like
            # mask grows from black trailing filaments. Its tip occupies the
            # old bite envelope, so the attack does not become misleading.
            shape(c,[(-19,-13),(-34,-28),(-35,-44),(-23,-34),(-8,-30),(0,-20),(-5,-9)],BLACK,EDGE,1.1)
            shape(c,[(-22,-4),(-39,-12),(-47,-9),(-35,-3),(-26,9),(-10,12)],BLACK,SILVER,1.1)
            rim(c,[(-35,-43),(-28,-31),(-14,-27),(-4,-20)],1.2)
            shape(c,[(-24,-8),(-19,-24),(-4,-28),(17,-19),(reach-7,-17),(reach+1,-11),
                     (reach+5,-4),(reach,6),(13,10),(0,16),(-20,11)],BLACK,EDGE,1.3)
            shape(c,[(-12,-23),(0,-24),(18,-18),(reach-8,-15),(reach+3,-6),(reach+1,3),
                     (reach-11,7),(17,2),(7,-7),(-4,-11)],EDGE,SILVER,.9)
            shape(c,[(1,-23),(15,-18),(reach-10,-13),(reach-1,-7),(reach-6,-6),(15,-11),(4,-14)],WHITE)
            shape(c,[(-21,-6),(-6,-5),(10,5),(2,12),(-14,11)],DARK)
            self._eye(c,(0,-9),-22,blink)
            if q:self._eye(c,(20,-12),28,blink,small=True)
            # Elongated slit rather than Squelch's rounded radial face.
            self._maw(c,(reach-3,-3),5.7,10.4,-13.)
            rim(c,[(-16,8),(-4,12),(10,8)],1.0)
            halo(c,2.8,.65)

    @staticmethod
    def _eye(c,at,tilt,blink,small=False):
        rx,ry=(4.7,2.5) if small else (9.,3.8)
        if blink:ry*=.25
        c.oval(at,rx+2.2,ry+1.8,'#626262',None,angle=tilt)
        c.oval(at,rx+1.,ry+.8,EDGE,None,angle=tilt)
        c.oval(at,rx,ry,WHITE,None,angle=tilt)

    @staticmethod
    def _maw(c,at,rx,ry,tilt):
        c.oval(at,rx+2.,ry+1.,MID,SILVER,.8,tilt)
        c.oval(at,rx,ry,BLACK,EDGE,.9,tilt)
        # A dark aperture with short inward-facing splinters, not the
        # broad ring of organic teeth on Void Squelch.
        for j in range(8):
            a=math.tau*j/8
            pts=[]
            for da,k in ((-.14,.91),(.14,.91),(0,.55)):
                pts.append(add(at,rot((rx*k*math.cos(a+da),ry*k*math.sin(a+da)),tilt)))
            c.poly(pts,EDGE,None)


_art=VoidWyvernArt()
TARGET_NAME=_art.TARGET_NAME
FRAME_SIZE=_art.FRAME_SIZE
GROUND=_art.GROUND
BODY_BOX=_art.BODY_BOX
ROWS=_art.ROWS
TWEENS=_art.TWEENS
ACTOR_METADATA=_art.ACTOR_METADATA
render_frame=_art.render_frame


def render(out_dir,**opts):
    return _art.render(out_dir,attack_hitboxes={
        'attack_side':_art.bite_hitbox('attack_side',_art.BITE_CONTACT),
        'dive':_art.bite_hitbox('dive',_art.DIVE_CONTACT),
    },**opts)


TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
