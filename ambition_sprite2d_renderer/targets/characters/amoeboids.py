"""Retro amoeboids: a single cell with a deformable membrane and flowing organs.

The contact envelope is authored in the platform plane, not a projected 3D
floor. A forward pseudopod extends, the cell mass streams into it, then the
trailing contact retracts. The same anatomy supports civilian and sentinel
roles. Membrane morphs use sampled contours; nuclei, optical vesicles and
vacuoles are separate reusable runtime parts, not baked full-frame art.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring.part_scene import PartScene, reflect
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.rig import frame_phase, smoothstep, smooth_track
from ...authoring.sheet_build import build_sheet
from ...core.curves import catmull_rom_path
from ...core.measure import body_metrics_for_box

FRAME_SIZE = (260, 188)
CX, GROUND = 130., 168.
INK = '#203039'
ROWS = [('idle', 12, 110), ('walk', 20, 65), ('run', 16, 50),
        ('talk', 12, 90), ('turnaround', 5, 100), ('notice', 6, 80),
        ('windup', 7, 85), ('attack_side', 12, 65), ('guard', 6, 90),
        ('hit', 6, 80), ('death', 10, 100), ('death_idle', 1, 200)]
LOOPS = {'idle', 'walk', 'run', 'talk', 'death_idle'}


@dataclass(frozen=True)
class AmoebaSpec:
    name: str
    display: str
    gel: tuple
    cortex: tuple
    shadow: str
    rim: str
    light: str
    nucleus: str
    nuclear_dark: str
    nuclear_light: str
    inclusion: str
    iris: str
    sentinel: bool = False


CIVILIAN = AmoebaSpec('amoeboid', 'Amoeboid', (78, 164, 151, 196),
    (125, 193, 155, 211), '#316568', '#83d5b8', '#e3f5c8',
    '#c87c77', '#764e65', '#efb799', '#d9bf76', '#e0ae62')
SENTINEL = AmoebaSpec('amoeboid_sentinel', 'Amoeboid Sentinel',
    (148, 100, 164, 205), (185, 136, 179, 220), '#624b81', '#dfa2cd',
    '#f9d7d4', '#cf965e', '#8b4b59', '#f8d6a0', '#ffc486', '#f6c77d', True)


@dataclass(frozen=True)
class Pose:
    front: float = 0.
    rear: float = 0.
    flow: float = 0.
    squash: float = 1.
    reach: float = 0.
    flare: float = 0.
    expression: int = 0
    collapse: float = 0.
    pulse: float = 0.


def gait(t, stride):
    """Contact goals in the moving sprite frame; substrate anchors in world x.

    Front contact advances first; rear contact stays put until weight transfer.
    The two contacts and the central mass return to the same local coordinates
    at the loop seam. Nominal animation speed is stride / loop duration.
    """
    front = stride * (smoothstep(t / .43) - t)
    rear = stride * (smoothstep((t - .50) / .50) - t)
    flow = stride * (smoothstep((t - .23) / .59) - t)
    return front, rear, flow


def pose(row, t):
    a = math.tau * t
    if row in ('walk', 'run'):
        front, rear, flow = gait(t, 35. if row == 'run' else 26.)
        return Pose(front, rear, flow, 1. - .13 * math.sin(math.pi*t)**2,
                    pulse=math.sin(a))
    if row == 'idle':
        return Pose(squash=1.+.025*math.sin(a), pulse=math.sin(a),
                    expression=2 if .75<t<.88 else 0)
    if row == 'talk':
        return Pose(squash=1.+.045*math.sin(a), reach=.40+.22*math.sin(a),
                    expression=1 if math.sin(2*a)>0 else 0, pulse=math.sin(a))
    if row == 'notice':
        u=math.sin(math.pi*t)
        return Pose(squash=1.+.17*u, flow=-5*u, flare=.35*u, expression=3)
    if row == 'windup':
        u=smoothstep(t)
        return Pose(front=-8*u,rear=-7*u,flow=-9*u,squash=1.-.10*u,
                    reach=-.4*u,flare=u,expression=4)
    if row == 'attack_side':
        u=smooth_track(t,[(0,-.4),(.20,-.4),(.40,1.0),(.57,1.0),(1,0.)])
        return Pose(front=10*max(0,u),rear=-5*max(0,u),flow=8*u,
                    squash=1.-.13*abs(u),reach=u,flare=.3,expression=4)
    if row == 'guard':
        u=smooth_track(t,[(0,0),(.4,1),(.7,1),(1,0)])
        return Pose(front=7*u,rear=-7*u,squash=1.-.28*u,flare=u,expression=4)
    if row == 'hit':
        u=math.sin(math.pi*t)
        return Pose(front=-3*u,rear=-8*u,flow=-11*u,squash=1.-.19*u,expression=3)
    if row in ('death','death_idle'):
        u=1. if row=='death_idle' else smoothstep(t)
        return Pose(front=11*u,rear=-11*u,squash=1.-.72*u,collapse=u,expression=2)
    return Pose()


# Clockwise envelope, starting at the rear contact. Upper lobes are not a
# helmet or separate head; the optic organs lie inside the same membrane.
PROFILE = [(-43,-2),(-56,-5),(-61,-14),(-55,-24),(-46,-26),
           (-48,-40),(-43,-56),(-29,-68),(-23,-81),(-12,-94),
           (4,-98),(17,-95),(30,-98),(47,-91),(59,-78),(60,-64),
           (63,-57),(60,-46),(59,-39),(65,-34),(62,-26),(58,-18),
           (69,-11),(67,-4),(53,-2),(31,-2),(11,-2),(-11,-2),(-28,-2)]
FRONT = [(-44,-2),(-58,-6),(-63,-16),(-56,-25),(-49,-25),
         (-48,-42),(-42,-61),(-31,-75),(-26,-86),(-12,-97),
         (0,-100),(13,-97),(27,-91),(34,-78),(43,-66),(45,-55),
         (54,-50),(60,-41),(57,-31),(49,-25),(49,-21),(59,-14),
         (64,-7),(53,-2),(33,-2),(12,-2),(-10,-2),(-25,-2),(-36,-2)]


def mix(a,b,t): return a+(b-a)*t


def poly(c, pts, col, edge=None, width=1.4):
    c.spline_polygon(pts,col,edge,width,steps=7)


def line(c, pts, col, width=1.2):
    c.spline_line(pts,col,width,steps=7)


class AmoebaArt:
    FRAME_SIZE = FRAME_SIZE
    GROUND = GROUND
    BODY_BOX = (CX-69, GROUND-104, CX+69, GROUND)

    def __init__(self, spec):
        self.spec = spec
        self.TARGET_NAME = spec.name
        if spec.sentinel:
            self.BODY_BOX = (CX-78, GROUND-112, CX+78, GROUND)
        self.base_rows = ROWS
        self.mirror_of = {r+'~mirrored':r for r,_,_ in ROWS if r!='turnaround'}
        self.rows = ROWS+[(r+'~mirrored',n,ms) for r,n,ms in ROWS if r!='turnaround']
        bindings = {'default':'idle','locomotion.walk':'walk','locomotion.run':'run',
                    'locomotion.turnaround':'turnaround','dialogue.talk':'talk',
                    'interaction.talk':'talk','combat.notice':'notice','combat.windup':'windup',
                    'action.melee.primary':'attack_side','combat.hurt':'hit','combat.death':'death'}
        self.metadata = {'actor':{'character_id':spec.name,'display_name':spec.display},
            'body':{'body_plan':'Amorphous','body_kind':'Standard','mass_class':'Medium',
                    'locomotion_hint':'Walk','traits':['alien','amorphous','pseudopods','translucent']},
            'visual':{'default_pose':'idle','portrait':{'animation':'idle','frame':0}},
            'tags':['alien','townsfolk']+(['sentinel'] if spec.sentinel else []),
            'actions':{'default_preset':'peaceful'},
            'animation_bindings':{k:{'animation':v,'events':[]} for k,v in bindings.items()},
            'authoring_description':('A single huge translucent cell with a lobed membrane, mobile optical '
                'vesicles, a visible nucleus and contractile vacuoles. It crawls by extending and retracting '
                'pseudopods. The sentinel has a reinforced cortical gel and an amber nucleus. Art only.')}

    def deformation(self, p, view):
        # Deform the *whole* cell in the contact plane. Weight of the upper
        # mass migrates later than the contact lobes, giving a streaming gait.
        # The rounded tip of the attacking pseudopod extends from the face
        # side of the main envelope, never as a disconnected limb.
        width=1.13 if self.spec.sentinel else 1.
        def P(pt):
            x,y=pt
            height=max(0.,min(1.,(-y-2.)/95.))
            lower=1.-smoothstep(height/.60)
            front=(x+43.)/96.; front=max(0.,min(1.,front))
            dx=lower*mix(p.rear,p.front,front)+(1-lower)*p.flow
            # Concentrate the lateral reach near the upper front lobe.
            grasp=smoothstep((x-40.)/16.)*(1.-smoothstep((abs(y+32.)-5.)/15.))*(1.-view*.75)
            x=x*width+dx+38*p.reach*grasp
            if self.spec.sentinel:
                x+=math.copysign(5*p.flare*height, x)
            yy=y*p.squash-8*p.reach*grasp
            return (x, min(-2.,yy))
        return P

    def contour(self,p,view):
        P=self.deformation(p,view)
        base=[(mix(a[0],b[0],view),mix(a[1],b[1],view)) for a,b in zip(PROFILE,FRONT)]
        if self.spec.sentinel:
            # A second dorsal lobe and thicker posterior cortex, not a helmet.
            base[5]=(-54,-46);base[6]=(-49,-66);base[7]=(-41,-76)
            base[8]=(-33,-94);base[9]=(-20,-103);base[10]=(-5,-96)
            base[11]=(8,-99);base[12]=(25,-106);base[13]=(46,-93)
        pts=[P(q) for q in base]
        # A spline can overshoot a flat contact run. Clamp after sampling.
        return [(x,min(-2.,y)) for x,y in catmull_rom_path(pts,steps=8)]

    def membrane(self,c,p,view,at):
        s=self.spec; P=self.deformation(p,view); outline=self.contour(p,view)
        key=('gel',p.front,p.rear,p.flow,p.squash,p.reach,p.flare,view)
        with c.part('membrane',at=at,key=key):
            c.poly(outline,s.gel,INK,2.1)
            # Layered translucent gel: a darker peripheral thickness and a
            # softly stepped inner volume, all clipped by construction to
            # the same closed contour. Keep broad regions semi-transparent.
            for k in range(1,15):
                u=k/15
                sx=1-.66*u; sy=1-.75*u
                yc=-42*p.squash-6*u*p.squash
                xc=-9*u+p.flow*.38
                inside=[(xc+(x-xc)*sx,yc+(y-yc)*sy) for x,y in outline]
                col=tuple(round(mix(a,b,min(1.,u*1.8))) for a,b in zip(s.gel,s.cortex))
                c.poly(inside,col,None)
            # Dense ventral cortex, with a shallow underside and a darker
            # fluid channel above the continuous contact surface.
            poly(c,[P(q) for q in [(-48,-9),(-31,-7),(-12,-9),(13,-9),(39,-7),
                 (56,-9),(44,-13),(14,-15),(-11,-13),(-34,-14)]],s.shadow)
            # Tiny suspended inclusions make the interior legible through
            # the translucent cell wall, without a uniform texture fill.
            # Thin channels and granules in the cortical gel.
            line(c,[P(q) for q in [(-38,-38),(-35,-49),(-27,-56),(-21,-54)]],s.shadow,1.3)
            line(c,[P(q) for q in [(31,-18),(42,-21),(45,-28),(41,-33)]],s.shadow,1.0)
            for x,y,r in [(-43,-17,2.8),(-32,-42,2),(-18,-69,2.1),(-5,-79,1.6),
                          (20,-81,2.3),(34,-59,1.5),(49,-17,2.4),(16,-14,1.6),(-24,-15,1.3)]:
                q=P((x,y));c.disk(q,r*max(.5,p.squash),s.rim,s.shadow,.65)
        return key

    def nucleus(self,c,at,angle,flatten):
        s=self.spec
        with c.part('nucleus',at=at,degrees=angle,scale_y=flatten,key='nucleus'):
            poly(c,[(-27,0),(-27,-11),(-18,-23),(-7,-25),(4,-21),(19,-19),
                    (27,-5),(25,10),(17,19),(3,24),(-12,21),(-23,13)],s.nuclear_dark,INK,1.8)
            poly(c,[(-24,-3),(-21,-14),(-11,-20),(3,-21),(16,-15),(23,-4),
                    (20,10),(12,17),(-1,20),(-15,16),(-22,8)],s.nucleus)
            # Lobed chromatin and a dense nucleolus distinguish this from a
            # brain or a mechanical power core.
            poly(c,[(-19,-7),(-15,-14),(-5,-16),(1,-10),(-3,-4),(-12,0),(-18,-2)],s.nuclear_light)
            poly(c,[(8,-15),(16,-11),(18,-2),(11,5),(5,0),(3,-7)],s.nuclear_light)
            poly(c,[(-14,6),(-5,3),(0,9),(-3,15),(-11,16)],s.nuclear_light)
            line(c,[(-23,4),(-15,1),(-6,-1),(0,-7),(4,-16)],s.nuclear_dark,1.9)
            line(c,[(0,18),(5,10),(14,9),(20,4)],s.nuclear_dark,1.5)
            c.oval((6,3),7.8,6.7,s.nuclear_dark,INK,1.0,-24)
            c.oval((4.5,1.2),4.7,3.6,s.nuclear_light,None,angle=-24)
            line(c,[(-21,-10),(-15,-18),(-7,-20)],s.light,1.5)
            line(c,[(-21,9),(-16,13),(-7,15)],s.nuclear_light,1.2)
            line(c,[(13,-15),(18,-11),(21,-5)],s.nuclear_dark,1.3)
            for x,y in [(-12,-9),(-5,13),(13,-9),(17,9),(-16,10)]:
                c.oval((x,y),1.8,.85,s.nuclear_dark,None,angle=-32)

    def vacuole(self,c,name,at,scale,angle,kind):
        s=self.spec
        with c.part(name,at=at,degrees=angle,scale_y=scale,key=('vacuole',kind)):
            rx,ry=(12,9) if kind==0 else (7,5.5)
            c.oval((0,0),rx,ry,s.shadow,INK,.9,-15)
            c.oval((-1,-1),rx-1.6,ry-1.3,s.rim,None,angle=-15)
            c.oval((1.4,1),rx*.67,ry*.60,s.gel,None,angle=8)
            line(c,[(-rx*.74,-1),(-rx*.47,-ry*.65),(0,-ry*.76)],s.light,1.25)
            c.disk((rx*.32,ry*.18),1.5,s.inclusion,None)

    def eye(self,c,name,at,angle,size,expression,far,flatten,view):
        s=self.spec
        with c.part(name,at=at,degrees=angle,scale_y=flatten,key=('eye',size,expression,far,view)):
            rx,ry=size,1.18*size
            c.oval((0,0),rx+2,ry+2,s.shadow,None,angle=-12)
            c.oval((0,-.6),rx+1,ry+.6,s.rim,None,angle=-12)
            if expression==2:
                line(c,[(-rx*.8,0),(0,2),(rx*.8,-1)],INK,2.)
            else:
                c.oval((0,0),rx,ry,'#f5e6ce',INK,.8,angle=-12)
                gaze=rx*mix(.26,0.,view)
                c.oval((gaze,-.6),rx*.63,ry*.80,s.iris,INK,.85)
                c.oval((gaze+rx*.09,-.7),rx*.40,ry*.65,'#26333c',None)
                c.oval((gaze-rx*.21,-ry*.34),2.2,2.9,'#fffbea',None)
                c.disk((gaze+rx*.38,ry*.32),1.0,'#fffbea',None)
                if expression==4:
                    poly(c,[(-rx-1,-ry-1),(rx+2,-ry-2),(rx+1,-ry*.27),(-rx,-ry*.55)],s.shadow,INK,1.)

    def surface(self,c,p,view,at,key):
        s=self.spec;P=self.deformation(p,view)
        with c.part('surface',at=at,key=('surface',key)):
            # Follow the actual deformed boundary for each view. Highlights
            # must never hang off the cell when it turns or collapses.
            contour=self.contour(p,view)
            def inset(q): return (q[0]*.94, mix(q[1],-45*p.squash,.055))
            for lo,hi,w in ((1,4,1.5),(5,11,2.1),(12,15,1.8),(16,18,1.4),(21,23,1.3)):
                c.line([inset(q) for q in contour[lo*8:hi*8]],s.light,w)
            L=lambda pts,col,w: line(c,[P(q) for q in pts],col,w)
            L([(-38,-6),(-20,-6),(1,-6),(24,-6),(42,-6)],s.rim,1.1)
            # A few surface reflections over the cytoplasm and nucleus.
            L([(-22,-70),(-18,-74),(-13,-76)],s.light,1.2)
            L([(-21,-51),(-17,-54),(-13,-54)],(*s.cortex[:3],135),1.8)
            # A second translucent reflection crosses the front membrane,
            # making the interior distinct from the outer surface.
            poly(c,[P(q) for q in [(-35,-62),(-27,-72),(-12,-80),(-9,-76),
                (-23,-66),(-29,-54)]],(*s.cortex[:3],66))
            L([(-31,-64),(-23,-73),(-15,-76)],(*s.cortex[:3],160),1.8)
            L([(-34,-25),(-20,-18),(-6,-17),(3,-19)],(*s.cortex[:3],145),1.1)
            L([(29,-39),(32,-34),(33,-28)],(*s.cortex[:3],145),1.0)
            if s.sentinel:
                # Reinforcing cortical inclusions: discrete, embedded amber
                # granules along the thicker rear and dorsal lobe.
                for x,y,r in [(-35,-62,3.6),(-25,-83,4.2),(-13,-88,3.2),
                              (19,-91,3.3),(-42,-35,2.6)]:
                    cx,cy=P((x,y));ry=r*max(.40,p.squash)
                    c.poly([(cx-r,cy),(cx-1,cy-ry),(cx+r,cy-1),(cx+1,cy+ry)],s.inclusion,s.shadow,.8)
                    c.line([(cx-r*.45,cy-.3),(cx-1,cy-ry*.65),(cx+r*.44,cy-.4)],s.light,.9)

    def scene(self,row,i,n,view=0.):
        t=frame_phase(i,n,row in LOOPS);p=pose(row,t)
        c=PartScene(self,subpixel=True); at=(CX,GROUND)
        P=self.deformation(p,view)
        def A(q):
            x,y=P(q);return (CX+x,GROUND+y)
        key=self.membrane(c,p,view,at)
        a=math.tau*t
        # Stream organelles through the interior at different rates. Their
        # morphology and placement stay distinct from the membrane samples.
        flat=max(.37,p.squash)
        self.vacuole(c,'contractile_vacuole',A((-33+2*p.pulse,-43)),flat,6*math.sin(a),0)
        self.vacuole(c,'food_vacuole',A((19+3*p.pulse,-23)),flat,-12,1)
        self.vacuole(c,'small_vacuole',A((-27,-18)),flat,12,1)
        self.nucleus(c,A((-7+3*p.pulse,-45+7*view)),5*p.pulse-8*p.reach,flat)
        # A few reusable mitochondria-like inclusions.
        for j,(x,y) in enumerate([(-18,-68),(22,-65),(34,-29),(-43,-30)]):
            with c.part('inclusion_'+str(j),at=A((x,y)),degrees=15*j+8*p.pulse,
                        scale_y=flat,key=('inclusion',j%2)):
                r=5 if j%2 else 4.4
                c.oval((0,0),r,2.9,self.spec.inclusion,self.spec.shadow,.9,-10)
                line(c,[(-2.8,.5),(-1.6,-1),(0,1),(1.5,-1),(2.6,.3)],self.spec.shadow,.75)
        # Two optical vesicles, one partially behind the other in profile.
        # Both lie inside the gel, without an extra humanoid head.
        eye_y=-70+3*p.collapse
        eye_scale=max(.47,1.-.54*p.collapse)
        self.eye(c,'eye_far',A((mix(24,-15,view),eye_y-5)), -8,
                 round(mix(8,10,view)*eye_scale,1),4 if self.spec.sentinel and p.expression==0 else p.expression,True,flat,view)
        self.eye(c,'eye_near',A((mix(42,15,view),eye_y+1)), 6,
                 round(11*eye_scale,1),4 if self.spec.sentinel and p.expression==0 else p.expression,False,flat,view)
        # The mouth is a flexible aperture on the cell's front membrane.
        m=A((mix(46,0,view),mix(-44,-56,view)))
        with c.part('mouth',at=m,key=('mouth',p.expression,view,p.collapse>0.8),scale_y=flat):
            if p.expression==1 or p.expression==3:
                c.oval((0,0),8 if p.expression==1 else 6,4.5,INK,self.spec.shadow,1.2,angle=-12)
                c.oval((1,1.8),4,1.6,self.spec.nucleus,None)
            else:
                line(c,[(-7,0),(-1,2),(5,1),(8,-2)],self.spec.shadow,2.4)
                line(c,[(-5,0),(-1,1.2),(6,-.4)],INK,1.)
        # Reflections are drawn last, so organs read as submerged instead of
        # stickers pasted on the surface.
        self.surface(c,p,view,at,key)
        return c

    def render_frame(self,row,i,n):
        if row=='turnaround':
            v=1.-abs(i-2)/2
            im=self.scene('idle',0,12,v).finish(ground_lock=True)
            return reflect(self,im) if i<2 else im
        base=self.mirror_of.get(row,row)
        im=self.scene(base,i,n).finish(ground_lock=True)
        return reflect(self,im) if row in self.mirror_of else im

    def render(self,out_dir,**opts):
        out_dir=Path(out_dir);out_dir.mkdir(parents=True,exist_ok=True);transform={}
        outputs=build_sheet(target=self.TARGET_NAME,rows=self.rows,render_fn=self.render_frame,
            out_dir=out_dir,frame_size=FRAME_SIZE,auto_crop=False,actor_metadata=self.metadata,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
            animation_key_map={r:r for r,_,_ in ROWS},mirror_of=self.mirror_of,
            pose_bodies='authored',parts=True,frame_transform_out=transform)
        # Membrane contours morph between sampled poses. Step these rows rather
        # than tween the organelles across an incompatible membrane raster.
        parts=publish_rig_flipbook(self.TARGET_NAME,self.rows,self.render_frame,outputs,transform,out_dir,
            require_parts=True)
        return [outputs[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if outputs.get(k)]+list(parts.values())


ART={s.name:AmoebaArt(s) for s in (CIVILIAN,SENTINEL)}
TARGETS={name:{'render':art.render,'actor_metadata':art.metadata} for name,art in ART.items()}
