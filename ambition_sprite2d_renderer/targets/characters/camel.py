"""Dromedary on the existing ungulate family; one hump, padded toes, pace."""
from __future__ import annotations
import math
from ...authoring.rig import add, sub, mul, unit, lerp_point, rotate_point as rot
from ...core.curves import bezier, catmull_rom_path
from PIL import Image, ImageFilter
from ._antelope_family import Antelope, AntelopeArt, shape, line, project, ROWS as UNGULATE_ROWS
from ._heavy_quadruped import blend
from . import _history_africa_kit as H

TARGET_NAME='camel'
PROFILE=Antelope(TARGET_NAME,coat='#c8a174',light='#e4c49a',shade='#a27952',far='#a48566',ink='#543e30',white='#ebd4b3',
    hip=64.,shoulder=50.,rump=31.,withers=44.,belly=34.,chest_width=24.,rump_width=24.,
    neck_rise=92.,neck_reach=43.,neck_base=26.,neck_top=13.,head_length=43.,head_width=18.,ear_length=11.,mane=0.,
    leg_lengths=(48.,45.),hind_lengths=(51.,45.),cannon=29.,leg_bulk=1.25,hoof_scale=1.,tail_length=59.,
    face_markings=False,pale_belly=False,stride=21.,lift=12.,stance=.74,attack_pitch=36.,run_stride=1.52,run_lift=1.55,
    run_bob=5.,run_pitch=3.,run_stance=.56,stance_spread=.80,rounded_chest=True,frame_size=(540,420))
ACTOR_METADATA=H.enemy_metadata(TARGET_NAME,'Dromedary Camel','green_sahara','Quadruped','Large','Heavy','Walk',['animal','camelid','desert','quadruped','no_hands'],
    'A single-humped dromedary with long lashes, a cleft upper lip, broad padded feet, and a lateral pacing gait.')
ACTOR_METADATA['tags']=['animal','history','camelid']
ACTOR_METADATA['animation_bindings'].update({f'locomotion.{name}':{'animation':name,'events':[]} for name in ('run','turnaround','graze')})

class CamelArt(AntelopeArt):
    NOTICE_MARK=False
    # Keep the clip durations. Sample the fast neck bends more often.
    ROWS=[(name,*{'graze':(48,30),'attack_side':(28,15)}.get(name,(n,ms)))
          for name,n,ms in UNGULATE_ROWS]
    def __init__(self):
        super().__init__(PROFILE,ACTOR_METADATA)
        self.BODY_BOX=(round(self.CENTER-83),round(self.GROUND-260),round(self.CENTER+103),round(self.GROUND+1))

    def gait_phases(self,run):
        # The fore and hind feet on one side move nearly together.
        return {'near_fore':0.,'near_hind':.05,'far_fore':.5,'far_hind':.55}

    def body_contour(self,p,yaw):
        """Sample one skin contour from the hump, around the neck and belly.

        The shoulder tangents stay in the body frame while the poll moves.
        The neck is not a rotated tube or an overlapping shoulder patch.
        """
        B=lambda a,f:[lerp_point(x,y,math.sin(math.radians(yaw))**2.6) for x,y in zip(a,f,strict=True)]
        _,head=self.head_pose(p,yaw)
        poll=rot(sub(head,p.origin),-p.pitch)
        # Order: throat root, brisket, belly, rump, hump, dorsal root.
        trunk=B([(63,14),(47,34),(12,40),(-25,33),(-52,30),(-72,19),
                 (-80,-8),(-74,-26),(-52,-32),(-39,-47),(-22,-78),(-4,-89),(17,-71),(28,-49)],
                [(27,-27),(34,-9),(35,14),(25,32),(8,41),(-12,39),
                 (-28,30),(-35,16),(-35,-7),(-33,-20),(-29,-30),(-24,-37),(-21,-42),(-17,-49)])
        ventral,dorsal=trunk[0],trunk[-1]
        # Endpoint derivatives are shared by the adjacent trunk and neck
        # curves. There is no corner when the neck crosses horizontal.
        dorsal_tangent=B([(15,10)],[(5,-13)])[0]
        ventral_tangent=B([(-8,15)],[(5,15)])[0]
        base=lerp_point(dorsal,ventral,.5)
        direction=unit(sub(poll,base))
        normal=(direction[1],-direction[0])
        # End the neck inside the rigid head, even when the head pitches.
        width=self.b.neck_top*(1-.14*math.sin(math.radians(yaw)))
        top=add(poll,mul(normal,width))
        bottom=sub(poll,mul(normal,width))
        length=math.dist(poll,base)
        reach=max(13.,length*.33)
        upper=bezier(dorsal,add(dorsal,dorsal_tangent),sub(top,mul(direction,reach)),top,n=32)
        lower=bezier(ventral,sub(ventral,ventral_tangent),sub(bottom,mul(direction,reach)),bottom,n=32)
        body=[trunk[0]]
        for j,(a,b) in enumerate(zip(trunk,trunk[1:])):
            ta=ventral_tangent if j==0 else mul(sub(b,trunk[j-1]),1/6)
            tb=dorsal_tangent if j==len(trunk)-2 else mul(sub(trunk[j+2],a),1/6)
            body.extend(bezier(a,add(a,ta),sub(b,tb),b,n=12)[1:])
        return body,upper,lower

    def foreshortened_contour(self,p,yaw):
        """When the neck overlaps the chest, project a separate skin ribbon.

        Union its fill with the trunk before applying the outer outline.
        This keeps the front view valid when the poll passes below the root.
        """
        base,head=self.head_pose(p,yaw)
        base=rot(sub(base,p.origin),-p.pitch)
        poll=rot(sub(head,p.origin),-p.pitch)
        d=unit(sub(poll,base))
        normal=(d[1],-d[0])
        start=add(base,(0,16))
        middle=lerp_point(base,poll,.5)
        end=poll
        # A foreshortened neck stays wide enough at its lateral surfaces.
        center=bezier(start,base,middle,end,n=32)
        upper=[];lower=[]
        for i,q in enumerate(center):
            t=i/32
            r=22*(1-t)+11*t
            upper.append(add(q,mul(normal,r)))
            lower.append(sub(q,mul(normal,r)))
        trunk=blend([(-80,-8),(-74,-26),(-52,-32),(-39,-47),(-22,-78),(-4,-89),(17,-71),(28,-49),(45,-42),(64,-33),(68,-9),(64,14),(47,34),(12,40),(-25,33),(-52,30),(-72,19)],
                    [(-29,-7),(-33,-27),(-24,-38),(-20,-52),(-14,-79),(0,-92),(14,-79),(21,-49),(28,-37),(34,-27),(35,-8),(34,14),(26,32),(8,41),(-12,39),(-28,30),(-35,16)],yaw)
        return catmull_rom_path(trunk,steps=12),upper,lower

    def torso(self,c,p,yaw):
        b=self.b; B=lambda a,f:blend(a,f,yaw)
        poll=rot(sub(self.head_pose(p,yaw)[1],p.origin),-p.pitch)
        overlap=yaw>=60 and poll[1]>-35
        if overlap:
            body,upper,lower=self.foreshortened_contour(p,yaw)
        else:
            body,upper,lower=self.body_contour(p,yaw)
        # One deforming body raster, with separate legs, head and ears.
        # Translation and pitch remain placement transforms.
        key=('camel_skin',yaw,tuple(round(v,5) for v in poll),round(p.pitch,5))
        with c.part('torso',at=p.origin,degrees=p.pitch,key=key):
            if c.cached:
                return
            if overlap:
                c.poly(body,b.coat,None)
                c.poly(upper+lower[::-1],b.coat,None)
            else:
                c.poly(body+upper[1:]+lower[::-1],b.coat,None)
            silhouette=c.local.image.getchannel('A')
            # Cross sections keep the neck colour patches on the moving
            # skin. Round their ends instead of closing a stripe squarely.
            def section(i,f):return lerp_point(upper[i],lower[i],f)
            ids=list(range(1,len(upper)))
            if not overlap:
                highlight=B([(-68,-17),(-49,-25),(-35,-39),(-20,-69),(-4,-80),(11,-65),(23,-43)],
                            [(-26,-18),(-22,-24),(-19,-30),(-16,-35),(-15,-39),(-13,-43),(-12,-46)])
                c.poly(catmull_rom_path(highlight+[section(i,.12+.035*math.sin(math.pi*i/32)) for i in ids[::3]]
                       +[section(i,.30+.07*math.sin(math.pi*i/32)) for i in reversed(ids[::3])]
                       +B([(25,-29),(-5,-43),(-23,-29),(-47,-16)],
                          [(-9,-30),(-10,-24),(-15,-19),(-22,-17)]),steps=5),b.light,None)
                shadow=B([(-73,3),(-48,15),(-22,21),(10,26),(38,20),(54,12)],
                         [(-30,3),(-22,16),(-10,24),(5,27),(20,20),(28,7)])
                c.poly(catmull_rom_path(shadow+[section(i,.78-.08*math.sin(math.pi*i/32)) for i in ids[::3]]
                       +[section(i,.95) for i in reversed(ids[::3])]
                       +B([(61,13),(46,32),(12,39),(-25,32),(-52,29),(-70,17)],
                          [(32,12),(24,31),(8,39),(-11,37),(-27,29),(-32,16)]),steps=5),b.shade,None)
            else:
                shape(c,[(-13,-76),(-5,-85),(7,-76),(15,-50),(9,-38),(-7,-43),(-18,-56)],b.light)
                shape(c,[section(i,.16) for i in ids[::3]]+[section(i,.34) for i in reversed(ids[::3])],b.light)
                shape(c,[section(i,.73) for i in ids[::3]]+[section(i,.95) for i in reversed(ids[::3])],b.shade)
            if yaw==0:
                for x,y in [(-34,-47),(-27,-60),(-13,-74),(5,-74),(15,-56),(-54,-20)]:
                    line(c,[(x-3,y+3),(x,y-2),(x+3,y+1)],b.shade,1.05)
            # Clip the paint to the skin before outlining only its exterior.
            # This also prevents highlights escaping the hump in a turn.
            c.local.image.putalpha(silhouette)
            outline=Image.new('RGBA',c.local.image.size)
            outline.paste(b.ink,mask=silhouette.filter(ImageFilter.MaxFilter(2*c.s+1)))
            outline.alpha_composite(c.local.image)
            c.local.image.paste(outline)

    def neck(self,c,p,yaw):
        # The neck skin is part of the torso raster. Keep the shared scene
        # hook for the separately posed head, without painting a second neck.
        return self.head_pose(p,yaw)[1]

    def head(self,c,p,at,yaw):
        b=self.b; B=lambda a,f:blend(a,f,yaw);angle=p.head_nod+p.pitch+p.nod*.18
        def A(q):return add(at,rot(q,angle))
        for s in (-1,1):
            root=project(-9,-14,s*11,yaw)
            with c.part(f'ear_{s:+d}',at=A(root),degrees=angle+s*9+p.ear,parent='head',key=('ear',yaw,s)):
                shape(c,[(-5,4),(-9,-3),(-7,-10),(-1,-14),(5,-11),(7,-4),(5,4)],b.coat,b.ink,1.3)
                shape(c,[(-4,0),(-5,-6),(-1,-10),(3,-7),(3,0)],b.shade)
        with c.part('head',at=at,degrees=angle,parent='torso',key=('camel_head',yaw,p.blink,round(p.jaw,2))):
            outline=B([(-21,1),(-18,-14),(-8,-23),(6,-22),(16,-13),(22,-5),(37,-2),(47,5),(48,13),(41,20),(27,22),(12,15),(0,15),(-13,10)],
                      [(-20,1),(-19,-14),(-10,-24),(0,-25),(10,-23),(19,-14),(20,-4),(18,5),(18,15),(11,24),(0,26),(-11,23),(-18,15),(-19,8)])
            shape(c,outline,b.coat,b.ink,1.9)
            shape(c,B([(-13,-11),(-6,-20),(5,-19),(15,-11),(22,-5),(4,-7),(-6,-4)], [(-15,-11),(-8,-21),(0,-22),(8,-21),(15,-11),(8,-5),(-8,-5)]),b.light)
            shape(c,B([(18,1),(31,-2),(44,4),(48,11),(42,19),(28,20),(17,12)], [(-16,5),(-8,0),(8,0),(16,5),(14,17),(0,24),(-14,17)]), '#d5bd99',b.ink,1.0)
            for s in ((1,) if yaw==0 else (-1,1)):
                x,y=B([(8,-9)],[(-s*13,-9)])[0]
                if p.blink:line(c,[(x-5,y),(x,y+2),(x+5,y)],b.ink,1.6)
                else:
                    c.oval((x,y),5.,3.5,'#6d523a',b.ink,1.3);c.oval((x+.5,y),3.1,2.,b.ink,None);c.disk((x-1,y-1),.85,'#fff0d2',None)
                line(c,[(x-6,y-1),(x-3,y-4),(x+3,y-3),(x+6,y-1)],b.ink,2.3)
                for k in range(3):c.line([(x-4+k*3,y-3),(x-5+k*3,y-6)],b.ink,.9)
            for s in ((1,) if yaw==0 else (-1,1)):
                x,y=B([(40,7)],[(s*8,7)])[0];c.oval((x,y),3.6,1.7,b.ink,None,angle=-20*s)
            x,y=B([(42,13)],[(0,13)])[0]
            line(c,[(x-10,y+4),(x-4,y+2),(x,y),(x+4,y+2)],b.ink,1.5)
            if yaw!=0:line(c,[(x,y-5),(x,y),(x+7,y+4)],b.ink,1.25)
            if p.jaw>.5:line(c,[(x-10,y+6),(x-2,y+6+p.jaw*.3),(x+5,y+5)],b.shade,1.1)

    def draw_foot(self,c,name,at,angle,yaw,near,fore):
        b=self.b; B=lambda a,f:blend(a,f,yaw);color=b.coat if near or yaw==90 else b.far
        with c.part(name+'_hoof',at=at,degrees=angle,parent=name+'_cannon',key=('camel_pad',yaw,near,fore)):
            shape(c,B([(-6,-9),(1,-10),(6,-4),(11,-1),(13,3),(10,5),(0,5),(-8,3)], [(-9,-8),(-5,-11),(5,-11),(9,-8),(11,0),(10,5),(0,6),(-10,5)]),color,b.ink,1.4)
            shape(c,B([(-7,1),(3,0),(12,2),(10,5),(-6,5)], [(-10,1),(0,1),(10,1),(10,5),(-10,5)]), '#79644d',b.ink,.85)
            for s in (-1,1):
                x,y=B([(9+s*2,1)],[(s*5,2)])[0];c.oval((x,y),2.2,2.1,'#a38d73',b.ink,.7)

ART=CamelArt(); FRAME_SIZE=ART.FRAME_SIZE; ROWS=ART.ROWS; render=ART.render; _render_frame=ART.render_frame
TARGETS={TARGET_NAME:{'render':render,'actor_metadata':ACTOR_METADATA}}
