"""The five Power Creeps share one articulated body plan.

The smallest animal snaps. The middle forms strike with a foreclaw.
The winged upper forms raise both forelimbs and strike the floor. Each has a separate attack
clock in the game content pack. Art does not apply damage or move the body.
"""
from __future__ import annotations

from dataclasses import dataclass
import math
from pathlib import Path

from ...authoring.part_scene import PartScene, reflect
from ...authoring.part_flipbook import publish_rig_flipbook
from ...authoring.sheet_build import build_sheet
from ...authoring.surface_gait import sample_step
from ...core.measure import body_metrics_for_box
from ...core.curves import bezier_segments
from ._rat_parts import limb_segment

INK = '#32233f'
SKIN = '#837098'
LIGHT = '#b19dc3'
SHADE = '#59476f'
BELLY = '#eed8ad'
CREST = '#943f68'
CREST_LIGHT = '#cf6996'
HORN = '#d8d0c9'
ELECTRIC = '#13b9ed'
CORE = '#d8fbff'
EYE = '#f6d24f'
ROWS = [('idle', 8, 110), ('walk', 8, 95), ('run', 8, 70),
        ('notice', 4, 100), ('windup', 6, 90), ('attack_side', 12, 90),
        ('attack_dash', 12, 85), ('hit', 4, 90), ('death', 8, 110),
        ('turnaround', 5, 85)]
TWEENS = [name for name, _, _ in ROWS if name != 'turnaround']


@dataclass(frozen=True)
class Form:
    level: int
    half: float
    shoulder: float
    depth: float
    head: float
    fore: float
    hind: float
    spine: float
    tail: float
    horn: float
    height: float
    wing: float = 0.


FORMS = (
    # Grow the front half disproportionately: the last animal is a walking
    # siege engine, not a uniformly enlarged version of the first.
    Form(1, 18, 15, 12, 12, 4.5, 3.8, 6, 18, 7, 24),
    Form(2, 31, 31, 19, 19, 10, 6, 15, 32, 19, 48),
    Form(3, 48, 56, 30, 29, 22, 11, 30, 46, 39, 85, 24),
    Form(4, 77, 94, 49, 42, 43, 18, 55, 62, 76, 150, 106),
    Form(5, 108, 134, 65, 57, 58, 27, 77, 107, 102, 240, 203),
)


def smooth(c, points, fill, edge=INK, width=1.4):
    c.spline_polygon(points, fill, edge, width, steps=7)


def arc(c, points, width=2.):
    c.line(points, '#167bb0', width + 4.)
    c.line(points, ELECTRIC, width + 2.)
    c.line(points, CORE, width)


def curved(c, start, segments, fill, edge=INK, width=1.4):
    c.poly(bezier_segments(start, segments, samples=12), fill, edge, width)


@dataclass(frozen=True)
class ViewBasis:
    """Shared anatomical axes for attachment points, toes and paint depth.

    x is forward, z is toward the animal's camera-side flank, h is up.
    This is an oblique illustration of a 3D rig, not a new runtime mesh.
    """
    cos: float
    sin: float
    pitch: float = .23

    def depth(self, x, z):
        return self.sin*x + self.cos*z

    def project(self, x, z, h=0.):
        return (self.cos*x-self.sin*z, self.pitch*self.depth(x,z)-h)


VIEWS = {
    'side': ViewBasis(1., 0., .14),
    'quarter': ViewBasis(math.cos(math.radians(53)), math.sin(math.radians(53))),
    'front': ViewBasis(0., 1.),
}


def paw_size(f, fore):
    r = f.fore if fore else f.hind
    return r*((.96+.055*f.level) if fore else .97)


def paw(c, view, pr, fore, level):
    """One anatomically oriented paw. Toe roots span the animal's width;
    nails curve forward and down along the same axis in every view.
    The nearer toe hides the farther one in profile, instead of drawing
    three front-facing nails across the side of a foot.
    """
    v = VIEWS[view]
    # Coordinates below are relative to the wrist's projection on the ground.
    # Reserve one sole plane for the entire foot, including the claw tips.
    sole = pr*v.pitch*(1.31*v.sin+.83*v.cos)
    def P(x,z,h=0.):
        a,b=v.project(pr*x,pr*z,pr*h)
        return (a,b-sole)
    # Silhouette of a rounded metacarpal, projected from its back, sides,
    # knuckle ridge and underside. The seam between arm and paw is internal.
    angles=[math.tau*i/40 for i in range(40)]
    samples=[]
    for a in angles:
        for h,scale in ((.03,.92),(.21,1.02),(.44,.78),(.60,.37)):
            samples.append(P(.03+.94*scale*math.cos(a),.83*scale*math.sin(a),h))
    def hull(points):
        points=sorted(set(points))
        def cross(o,a,b):return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
        def half(ps):
            out=[]
            for q in ps:
                while len(out)>=2 and cross(out[-2],out[-1],q)<=0:out.pop()
                out.append(q)
            return out[:-1]
        return half(points)+half(reversed(points))
    c.poly(hull(samples),SKIN,INK,max(.8,pr*.032))
    smooth(c,[P(-.59,-.40,.34),P(-.33,-.40,.48),P(.02,-.31,.55),
              P(.40,-.15,.44),P(.18,.29,.40),P(-.29,.26,.37)],LIGHT,None)
    # Toe volume and curved keratin. The outer toes are slightly shorter.
    # Paint along actual camera depth; the material is identical on both sides.
    # At exact profile, the nearer digit occludes the other two almost
    # completely. Show the tip of the centre nail just ahead of it; drawing
    # three full nail silhouettes in that view creates a six-clawed rake.
    offsets=(-.53,0.,.53) if view!='side' else (0.,.53)
    for z in sorted(offsets,key=lambda z:v.depth(.64,z)):
        end=1.15-.22*abs(z)
        # A rounded toe extends from the paw's metacarpal. Use its visible
        # projected hull, then add a tapered nail rooted above the tip.
        samples=[]
        for a in angles:
            for h,scale in ((.035,.84),(.18,1.),(.36,.74),(.43,.40)):
                samples.append(P(.59+.51*scale*math.cos(a),z+.30*scale*math.sin(a),h))
        c.poly(hull(samples),SKIN,INK,max(.7,pr*.024))
        # The outline is a curved patch on the digit's dorsal/distal surface.
        # Its two basal edges narrow to a tip in the forward direction.
        if view=='side':
            curved(c,P(.67,z,.36),[(P(.83,z,.44),P(1.07,z,.32),P(end+.16,z,.045)),
                   (P(1.00,z,.06),P(.82,z,.08),P(.72,z,.13)),
                   (P(.66,z,.19),P(.64,z,.29),P(.67,z,.36))],HORN,INK,max(.6,pr*.023))
            c.line([P(.76,z,.36),P(.96,z,.28)],'#f5e9dc',max(.6,pr*.035))
        else:
            curved(c,P(.65,z-.22,.29),[(P(.61,z-.16,.45),P(.67,z+.16,.45),P(.74,z+.23,.31)),
                   (P(.99,z+.18,.26),P(1.10,z+.07,.09),P(end+.16,z,.045)),
                   (P(1.04,z-.13,.075),P(.81,z-.21,.14),P(.65,z-.22,.29))],HORN,INK,max(.6,pr*.023))
            c.spline_line([P(.70,z-.12,.35),P(.81,z-.10,.31),P(.98,z-.055,.20)],'#f5e9dc',max(.6,pr*.035),steps=8)
    if fore and level>=2:
        points=[P(-.32,-.46,.44),P(-.12,-.28,.56),P(-.22,-.07,.57),P(.15,.17,.52),P(.04,.36,.43)]
        c.line(points,ELECTRIC,max(.8,pr*.043))
        if level>=3:c.line(points,CORE,max(.6,pr*.017))


def bump(t, a, b, d):
    """Rise to a peak at b, then fall to zero at d."""
    return max(0., min(1., (t-a)/(b-a), (d-t)/(d-b)))


class PowerCreep:
    def __init__(self, f):
        self.f = f
        # The common unit is an art pixel, not a normalized cell. Smaller
        # creatures do not pay for the huge creature's animation canvas.
        self.FRAME_SIZE = ((160, 120), (240, 180), (352, 256), (640, 480), (880, 640))[f.level-1]
        self.CX = (self.FRAME_SIZE[0]-1)*.5
        self.GROUND = self.FRAME_SIZE[1] - (18, 23, 31, 44, 55)[f.level-1]
        self.TARGET_NAME = f'power_creep_{f.level}'
        # The core is the torso and load-bearing limbs. Exclude tail, horns,
        # crest, electric effects and extended jaws/claws from the body box.
        self.BODY_BOX = (round(self.CX-f.half), round(self.GROUND-f.shoulder-f.depth),
                         round(self.CX+f.half+1), round(self.GROUND+1))
        self.ACTOR_METADATA = {
            'actor': {'character_id': self.TARGET_NAME, 'display_name': f'Power Creep {("I", "II", "III", "IV", "V")[f.level-1]}'},
            'body': {'body_plan': 'Quadruped', 'body_kind': 'Standard',
                     'mass_class': ('Light','Medium','Heavy','Heavy','Heavy')[f.level-1],
                     'traits': ['enemy', 'beast', 'quadruped', 'no_hands', 'power_creep'],
                     'locomotion_hint': 'Walk'},
            'visual': {'default_pose': 'idle', 'portrait': {'animation': 'idle', 'frame': 0}},
            'tags': ['enemy', 'beast', 'power_creep'],
            'authoring_description': 'A purple reptilian animal with a cream jaw, magenta dorsal plates and electric horns. It progresses from a timid tiny crawler to a towering armored storm dragon with massive forelimbs and articulated wings.',
            'animation_bindings': {key: {'animation': row, 'events': []} for key, row in (
                ('default','idle'), ('locomotion.walk','walk'), ('locomotion.run','run'),
                ('locomotion.turnaround','turnaround'), ('combat.hurt','hit'),
                ('combat.death','death'), ('attack.bite','attack_side'),
                ('attack.lunge','attack_dash'))},
        }

    def tail(self, c, at, angle, view):
        f = self.f
        L = f.tail * (.40 if view == 'front' else .73 if view == 'quarter' else 1.)
        with c.part('tail', at=at, degrees=angle, parent='torso', key=('tail',view)):
            k = (.43,.74,1.,1.27,1.85)[f.level-1]
            smooth(c, [(6*k,-8*k),(-L*.22,-3*k),(-L*.53,9*k),(-L*.81,10*k),(-L,2*k),
                       (-L*.82,15*k),(-L*.52,17*k),(-L*.22,9*k),(7*k,10*k)], SHADE)
            # Keep the baby's tail tip proportionally tiny.
            k = (.49,.72,.90,1.12,1.63)[f.level-1]
            curved(c, (-L+4*k,8*k), [((-L-3*k,5*k),(-L-6*k,-1*k),(-L-3*k,-10*k)),
                    ((-L-13*k,-6*k),(-L-18*k,2*k),(-L-20*k,12*k)),
                    ((-L-15*k,10*k),(-L-11*k,14*k),(-L-10*k,18*k)),
                    ((-L-6*k,14*k),(-L+k,11*k),(-L+4*k,8*k))], CREST)
            c.spline_line([(-L*.90,9*k),(-L*.56,12*k),(-L*.25,4*k)], LIGHT, max(.65,1.3*k), steps=8)

    def torso(self, c, at, view):
        f = self.f
        H = f.half * (.67 if view == 'front' else .79 if view == 'quarter' else 1.)
        D = f.depth
        bulk = min(1.15, (f.level-1)/3)
        with c.part('torso', at=at, key=('torso',view)):
            smooth(c,[(-H,D*.12),(-H*.78,-D*(.53-.14*bulk)),(-H*.20,-D*.89),(H*.52,-D*(1.07+.13*bulk)),
                      (H+3,-D*.25),(H*.76,D*.74),(H*.10,D*.98),(-H*.70,D*.60)],SKIN)
            smooth(c,[(-H*.81,-D*.26),(-H*.44,-D*.63),(H*.30,-D*.79),(H*.60,-D*.52),
                      (H*.14,-D*.36),(-H*.38,-D*.14)], LIGHT, None)
            smooth(c,[(-H*.80,D*.17),(-H*.38,D*.33),(H*.22,D*.14),(H*.75,-D*.16),
                      (H*.68,D*.65),(H*.10,D*.84),(-H*.55,D*.53)],BELLY, None)
            for k in (-.35,-.02,.31,.56):
                c.spline_line([(H*k,D*.35),(H*(k+.07),D*.53),(H*(k+.12),D*.68)], '#bba18c', 1.15, steps=8)
            smooth(c,[(-H*.76,D*.34),(-H*.20,D*.59),(H*.40,D*.58),(H*.26,D*.77),(-H*.48,D*.68)], '#d4b995',None)
        # Swept, overlapping dorsal fins: curved leading edges, sharp tips.
        count = (4,5,6,7,9)[f.level-1]
        for j in range(count):
            u=j/(count-1)
            x = -H*.84+u*H*1.50
            y = -D*(.38+.50*u)
            h = f.spine*(.46+.63*math.sin(u*math.pi*.86))
            with c.part(f'crest_{j}',at=(at[0]+x,at[1]+y),parent='torso',key=('crest',j,view)):
                if view == 'front':
                    curved(c, (-h*.43,4), [((-h*.47,-h*.22),(-h*.20,-h*.83),(0,-h)),
                           ((h*.17,-h*.72),(h*.48,-h*.38),(h*.48,4)),
                           ((h*.19,7),(-h*.16,7),(-h*.43,4))], CREST)
                    c.spline_line([(-h*.26,0),(-h*.18,-h*.40),(0,-h*.83)],CREST_LIGHT,1.5,steps=8)
                else:
                    curved(c, (-h*.42,5), [((-h*.43,-h*.33),(-h*.68,-h*.74),(-h*1.12,-h*.98)),
                           ((-h*.25,-h*1.03),(h*.44,-h*.73),(h*.70,-h*.18)),
                           ((h*.79,1),(h*.63,5),(h*.49,7)),
                           ((h*.16,9),(-h*.18,8),(-h*.42,5))], CREST)
                    curved(c, (-h*.85,-h*.86), [((-h*.22,-h*.87),(h*.26,-h*.64),(h*.48,-h*.29)),
                           ((h*.15,-h*.42),(-h*.23,-h*.52),(-h*.43,-h*.40)),
                           ((-h*.53,-h*.60),(-h*.68,-h*.75),(-h*.85,-h*.86))], CREST_LIGHT,None)

    def wing(self, c, root, view, sign, spread, flap):
        """Project the paired bat wings from the same articulated 3D landmarks.

        The humerus, wrist and three finger tips are all expressed in the
        torso frame. Membrane and spars share these joints, including during
        folding. Both sides use the same palette; paint order handles depth.
        """
        f = self.f
        if not f.wing:
            return
        v = VIEWS[view]
        span = f.wing
        # Dorsolateral mount: behind and above the foreleg socket.
        rx, rz, rh = -f.half*.14, sign*f.depth*.62, f.depth*.76
        ox, oy = v.project(rx, rz, rh)
        # A small side-view stagger exposes the far wing without a tint.
        if view == 'side':
            ox += -sign*span*.08
        # Wrist bends outward on opening. All trailing finger endpoints
        # follow the same folding motion, rather than sliding on the torso.
        sweep = .62+.38*spread
        def P(x,z,h):
            return v.project(span*x*(.87-.12*spread),
                             sign*span*z*sweep,
                             span*(h*(.67+.33*spread)+flap*z))
        mount=P(0,0,0)
        elbow=P(-.31,.35,.44)
        wrist=P(-.12,.71,1.06)
        outer=P(-.46,1.55,.80)
        mid=P(-1.02,1.14,.33)
        inner=P(-.69,.64,-.02)
        base=P(-.18,.17,-.13)
        # A local pivot in the middle of the span keeps large wing rasters
        # inside PartScene's existing local paint canvas.
        points=[mount,elbow,wrist,outer,mid,inner,base]
        px=(min(x for x,y in points)+max(x for x,y in points))*.5
        py=(min(y for x,y in points)+max(y for x,y in points))*.5
        def Q(x,z,h):
            a,b=P(x,z,h); return a-px,b-py
        def mix(a,b,t):return (a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t)
        def off(p):return p[0]-px,p[1]-py
        m,e,w,o,d,k,b=map(off,points)
        # The wing has a curved leading edge and three scalloped trailing
        # membranes. Finger tips are not independent floating triangles.
        name=('near_' if sign==1 else 'far_')+'wing'
        size=(f.level,view,sign,round(spread,4),round(flap,4))
        with c.part(name, at=(root[0]+ox+px,root[1]+oy+py),parent='torso',key=('wing',size)):
            curved(c,m,[ (mix(m,e,.38),mix(m,e,.82),e),
                (Q(-.40,.42,.70),Q(-.34,.61,1.04),w),
                (Q(-.18,1.04,1.13),Q(-.34,1.41,.98),o),
                (Q(-.42,1.30,.71),Q(-.64,1.04,.55),d),
                (Q(-.71,.88,.46),Q(-.51,.68,.34),k),
                (Q(-.50,.46,.13),Q(-.28,.23,.04),b),
                (Q(-.05,.10,-.10),Q(.02,.02,-.06),m)], '#49558d', INK, max(1.,span*.014))
            # Cyan-violet membrane highlights follow the shared fingers.
            curved(c,w,[(Q(-.24,.91,.96),Q(-.39,1.21,.84),Q(-.43,1.40,.80)),
                (Q(-.49,1.12,.67),Q(-.65,.86,.45),Q(-.89,1.05,.35)),
                (Q(-.48,.73,.51),Q(-.41,.67,.76),w)], '#6b89bf', None)
            curved(c,e,[(Q(-.40,.48,.46),Q(-.58,.55,.12),Q(-.62,.62,.03)),
                (Q(-.35,.43,.22),Q(-.23,.34,.18),Q(-.16,.18,-.08)),
                (Q(-.13,.26,.12),Q(-.24,.31,.30),e)], '#7971a9', None)
            # Three spars share the wrist. The supporting arm is magenta
            # chitin, not a separate dark-colored far-side wing.
            width=max(1.2,span*.043)
            for end in (o,d,k):
                c.spline_line([w,mix(w,end,.46),end],INK,width*.60,steps=8)
                c.spline_line([w,mix(w,end,.43),end],CREST_LIGHT,width*.28,steps=8)
            c.spline_line([m,e,w],INK,width*1.55,steps=12)
            c.spline_line([m,e,w],CREST,width*1.15,steps=12)
            c.spline_line([m,e,w],CREST_LIGHT,width*.35,steps=12)
            c.oval(w,width*.58,width*.49,CREST,INK,max(.7,width*.13))
            # Jagged light veins belong to the membrane (same joints).
            if f.level>=4:
                path=[mix(w,o,.29),Q(-.27,.94,.86),Q(-.38,.92,.71),Q(-.46,1.08,.76),mix(w,d,.83)]
                arc(c,path,max(.65,span*.007))
                if f.level==5:
                    arc(c,[mix(w,k,.22),Q(-.32,.58,.65),Q(-.41,.55,.45),Q(-.38,.53,.38),mix(w,k,.80)],1.1)

    def limb(self,c,name,top,elbow,ankle,foot,fore,view,charged):
        f=self.f
        r=f.fore if fore else f.hind
        pr=paw_size(f,fore)
        # Same proportions, pigments and markings on both sides. Depth is
        # expressed by projection and occlusion, not a far-side paint color.
        parent=name+'_shoulder' if fore else 'torso'
        limb_segment(c,name+'_upper',top,elbow,r*.74,r*.65,SKIN,LIGHT,INK,parent=parent)
        if fore:
            with c.part(name+'_shoulder',at=top,parent='torso',key=('shoulder',view)):
                smooth(c,[(-r*.84,r*.30),(-r*.94,-r*.30),(-r*.57,-r*.86),(r*.22,-r*.99),
                          (r*.82,-r*.54),(r*.94,r*.12),(r*.52,r*.68),(-r*.38,r*.62)],SKIN,INK,max(.9,r*.037))
                smooth(c,[(-r*.72,-r*.25),(-r*.40,-r*.73),(r*.18,-r*.80),(r*.52,-r*.47),
                          (r*.26,-r*.20),(-r*.22,-r*.08)],LIGHT,None)
                if f.level>=3:
                    smooth(c,[(-r*.72,-r*.02),(-r*.38,r*.23),(r*.19,r*.32),(r*.64,r*.12),
                              (r*.41,r*.46),(-r*.22,r*.48),(-r*.53,r*.31)],SHADE,None)
                if f.level>=2:
                    for x,y,sz in ((-.32,-.53,.12),(-.06,-.64,.10),(.19,-.45,.14)):
                        c.oval((x*r,y*r),sz*r,sz*r*.62,'#786186',None,angle=-20)
                if f.level>=4:
                    # Swept ivory shoulder carapace, rooted on the joint.
                    curved(c,(-r*.82,-r*.35), [((-r*.72,-r*.90),(-r*.20,-r*1.13),(r*.25,-r*.98)),
                        ((r*.49,-r*.86),(r*.67,-r*.61),(r*.81,-r*.44)),
                        ((r*.43,-r*.58),(r*.14,-r*.47),(-r*.12,-r*.21)),
                        ((-r*.37,-r*.36),(-r*.64,-r*.35),(-r*.82,-r*.35))],HORN,INK,max(.9,r*.027))
                    c.spline_line([(-r*.70,-r*.47),(-r*.34,-r*.82),(r*.17,-r*.87),(r*.54,-r*.65)],'#f8eadb',max(.8,r*.035),steps=10)
                if f.level>=3:
                    arc(c,[(-r*.68,-r*.24),(-r*.37,-r*.50),(-r*.15,-r*.24),(r*.10,-r*.35)],.85 if f.level==3 else 1.3)
        # Shoulder/elbow/wrist are distinct projected anatomical landmarks.
        # Overlap joint interiors, taper at the wrist and keep the limb's
        # visible silhouette continuous. Paint the forearm and paw last.
        lower = min(.86, .78+.06*(f.level-3)) if fore and f.level>=3 else .69
        def armor(c,left,right,L):
            # Short scutes stay on the interior of the forearm, even when
            # the elbow folds during a lifted attack.
            for u in (.30,.62):
                y=L*u
                k=min(r*.10,L*.09)
                c.spline_line([(-r*.48,y-k),(-r*.18,y+k),(r*.19,y),(r*.50,y-k)],SHADE,max(.7,r*.035),steps=8)
                c.spline_line([(-r*.42,y-2*k),(-r*.15,y),(r*.14,y-k)],LIGHT,max(.6,r*.025),steps=8)
            if f.level>=4:
                arc(c,[(-r*.40,L*.18),(-r*.07,L*.34),(-r*.19,L*.46),(r*.30,L*.59),(r*.09,L*.71),(r*.46,L*.85)],1.1)
        limb_segment(c,name+'_lower',elbow,ankle,r*.65,r*lower,SKIN,LIGHT,INK,parent=name+'_upper',
                     markings=armor if fore and f.level>=3 else None,
                     mark_key=('scutes',f.level) if fore and f.level>=3 else None)
        with c.part(name+'_paw',at=foot,parent=name+'_lower',key=('paw',fore,view)):
            paw(c,view,pr,fore,f.level)
        if charged and fore:
            with c.part(name+'_charge',at=elbow,parent=name+'_lower',key=('charge',fore)):
                arc(c,[(-r*.68,-r*.40),(-r*.15,-r*.25),(r*.31,-r*.09),(-r*.07,r*.14),(r*.70,r*.43)],1.35)

    def head(self,c,at,view,gape,blink,alarm):
        f=self.f; h=f.head
        front=view=='front'; quarter=view=='quarter'
        # The quarter view has an independent broad face, not a profile with a second eye pasted on.
        face=front or quarter
        offset=h*.16 if quarter else 0.
        with c.part('jaw',at=(at[0],at[1]+h*.24),degrees=(0 if front else gape*24),parent='skull',key=('jaw',view)):
            if face:
                smooth(c,[(-h*.86+offset,-h*.12),(-h*.70+offset,h*.38),(offset,h*.62),(h*.70+offset,h*.36),(h*.92+offset,-h*.12),(offset,-h*.18)],BELLY)
                c.spline_line([(-h*.76+offset,-h*.06),(-h*.31+offset,h*.13),(offset,h*.18),(h*.47+offset,h*.12),(h*.81+offset,-h*.10)],INK,1.6,steps=8)
            else:
                smooth(c,[(-h*.66,-h*.19),(h*.29,-h*.13),(h*1.11,-h*.22),(h*.96,h*.31),(h*.42,h*.57),(-h*.45,h*.40)],BELLY)
                c.spline_line([(-h*.42,-h*.02),(-h*.08,h*.13),(h*.44,h*.20),(h*.97,-h*.06)],INK,1.6,steps=8)
            for x in ((-.56,.59) if face else (.15,.69)):
                xx=h*x+offset
                c.poly([(xx-h*.10,-h*.06),(xx+h*.13,-h*.06),(xx+h*.02,h*.15)], '#fff1d9', INK,.55)
        # Ear fins tuck behind the cheeks; the head covers their roots.
        for j in (-1,1):
            ex=(j*h*.82+offset*.5 if face else -h*.67+j*h*.13)
            ey=-h*.40-(0 if j==1 else h*.12)
            with c.part(f'ear_{j}',at=(at[0]+ex,at[1]+ey),parent='skull',key=('ear',view,j)):
                sign=j if face else -1
                curved(c,(0,4), [((sign*h*.23,-h*.04),(sign*h*.48,-h*.27),(sign*h*.77,-h*.35)),
                        ((sign*h*.60,-h*.04),(sign*h*.57,h*.26),(sign*h*.27,h*.32)),
                        ((sign*h*.12,h*.24),(0,5),(0,4))],CREST)
                c.spline_line([(0,2),(sign*h*.29,-h*.06),(sign*h*.58,-h*.24)],CREST_LIGHT,1.2,steps=8)
        with c.part('skull',at=at,parent='torso',key=('skull',view)):
            if face:
                smooth(c,[(-h*.97,-h*.09),(-h*.79,-h*.66),(-h*.27,-h*.92),(h*.36,-h*.91),
                          (h*.87,-h*.59),(h*1.02,-h*.10),(h*.70+offset,h*.28),(offset,h*.34),(-h*.66,h*.28)],SKIN)
                smooth(c,[(-h*.70,-h*.55),(-h*.30,-h*.78),(h*.26,-h*.77),(h*.67,-h*.53),
                          (h*.34,-h*.39),(0,-h*.48),(-h*.38,-h*.38)],LIGHT,None)
                smooth(c,[(-h*.69+offset,h*.08),(-h*.21+offset,-h*.01),(h*.25+offset,-h*.01),(h*.73+offset,h*.08),(offset,h*.29)],SHADE,None)
                for x in (-.18,.18): c.oval((offset+x*h,h*.075),h*.048,h*.030,INK,None,angle=18 if x>0 else -18)
            else:
                smooth(c,[(-h*.89,-h*.10),(-h*.76,-h*.70),(-h*.21,-h*.90),(h*.40,-h*.72),(h*.69,-h*.38),
                          (h*1.10,-h*.10),(h*1.04,h*.11),(h*.46,h*.29),(-h*.51,h*.23)],SKIN)
                smooth(c,[(-h*.60,-h*.52),(-h*.21,-h*.75),(h*.26,-h*.59),(h*.47,-h*.36),(h*.03,-h*.38)],LIGHT,None)
                smooth(c,[(h*.20,-h*.04),(h*.63,-h*.14),(h*1.02,-h*.04),(h*.76,h*.17),(h*.35,h*.19)],SHADE,None)
                c.oval((h*.89,-h*.015),h*.068,h*.042,INK,None,angle=-17)
            # Fangs hang over the cream lower jaw, and remain attached to the skull.
            for x in ((-.58,.60) if face else (.19,.72)):
                xx=h*x+offset
                yy=h*(.24 if face else .16)
                c.poly([(xx-h*.095,yy),(xx+h*.095,yy),(xx+h*.028,yy+h*.17)], '#fff3d9', INK,.65)
        if f.level==5:
            for j in (-1,1):
                sign=j if face else -1
                x=j*h*.70 if face else -h*.69+j*h*.13
                with c.part(f'crown_spur_{j}',at=(at[0]+x,at[1]-h*.64),parent='skull',key=('crown_spur',view,j)):
                    curved(c,(0,0),[((sign*h*.17,-h*.25),(sign*h*.56,-h*.61),(sign*h*.96,-h*.93)),
                        ((sign*h*.72,-h*.48),(sign*h*.57,-h*.14),(sign*h*.35,h*.13)),
                        ((sign*h*.22,h*.20),(sign*h*.03,h*.09),(0,0))],CREST,INK,1.4)
                    arc(c,[(sign*h*.16,-h*.04),(sign*h*.39,-h*.35),(sign*h*.34,-h*.48),(sign*h*.82,-h*.84)],1.3)
        # Solid, broad lightning silhouettes with a blue edge and luminous inner face.
        for j in (-1,1):
            hx=(j*h*.43+offset*.3 if face else -h*.29+j*h*.39)
            hy=-h*.76-(0 if j==1 else h*.07)
            H=f.horn*(.84 if j==-1 and not front else 1.)
            sign=j if front else -1 if j==-1 or not quarter else 1
            with c.part(f'horn_{j}',at=(at[0]+hx,at[1]+hy),parent='skull',key=('horn',view,j)):
                def P(x,y): return sign*x*H,y*H
                pts=[P(-.15,.13),P(-.04,-.37),P(.20,-.30),P(-.01,-.72),P(.80,-1.06),
                     P(.40,-.62),P(.64,-.54),P(.25,-.06),P(.13,.13)]
                if f.level>=4:
                    curved(c,P(-.15,.13),[(P(-.18,-.06),P(-.12,-.27),P(-.08,-.39)),
                        (P(.03,-.36),P(.12,-.32),P(.18,-.30)),
                        (P(.08,-.45),P(-.08,-.60),P(-.01,-.72)),
                        (P(.23,-.83),P(.59,-.96),P(.80,-1.06)),
                        (P(.64,-.86),P(.46,-.72),P(.36,-.61)),
                        (P(.49,-.61),P(.54,-.56),P(.60,-.54)),
                        (P(.41,-.34),P(.28,-.09),P(.13,.13)),
                        (P(.05,.14),P(-.05,.14),P(-.15,.13))],ELECTRIC,'#087fb5',1.4)
                    c.poly([P(-.08,.07),P(-.01,-.30),P(.23,-.22),P(.07,-.68),P(.67,-.96),
                            P(.27,-.56),P(.47,-.49),P(.07,.07)],CORE,None)
                else:
                    c.poly(pts,'#159fdb','#087fb5',1.0 if f.level<3 else 1.5)
                    c.poly([P(-.07,.04),P(.03,-.27),P(.27,-.22),P(.09,-.68),P(.65,-.95),
                            P(.32,-.56),P(.50,-.49),P(.16,-.01)],CORE,None)
        eyes=[(-.43,1),(.43,-1)] if front else ([(-.43,1),(.48,-1)] if quarter else [(.22,1)])
        for j,(x,slant) in enumerate(eyes):
            with c.part(f'eye_{j}',at=(at[0]+h*x,at[1]-h*.28),parent='skull',key=('eye',view,j,blink,alarm)):
                if blink:
                    c.line([(-h*.30,0),(h*.30,h*.04*slant)],INK,1.9)
                else:
                    # The baby is wide-eyed and anxious; its successors get
                    # steadily more confident and predatory.
                    w=h*(.85 if quarter and j==0 else 1.)
                    if f.level==1:
                        c.oval((0,h*.065),w*.32,h*.24,EYE,INK,1.)
                        c.oval((w*.06,h*.08),h*.085,h*.13,INK,None)
                        c.oval((w*.03,h*.015),h*.032,h*.045,'#fff7e5',None)
                        continue
                    smooth(c,[(-w*.32,-h*.12*slant),(-w*.05,-h*.06),(w*.32,h*.10*slant),
                              (w*.22,h*.25),(-w*.06,h*.27),(-w*.27,h*.14)],EYE,INK,1.15)
                    c.oval((w*.065,h*.10),h*.050,h*.105,INK,None)
                    c.spline_line([(-w*.34,-h*.17*slant),(-w*.04,-h*.08),(w*.34,h*.06*slant)],INK,1.5+.55*f.level,steps=8)

    def scene(self,anim,i,n,view='side'):
        f=self.f; c=PartScene(self,subpixel=True)
        t=i/max(1,n-1); a=math.tau*i/max(1,n)
        walk=anim in ('walk','run'); strike=anim in ('attack_side','attack_dash'); dash=anim=='attack_dash'
        charge=(anim=='windup' or strike and .33<=t<=.72) and f.level>=3
        peak=bump(t,.16,.53,.84) if strike else 0.
        impact=(.46<=t<=.72) and strike
        prep=bump(t,0,.26,.46) if strike else (.75 if anim=='windup' else 0.)
        dead=min(1,t*1.6) if anim=='death' else 0.
        hurt=math.sin(math.pi*t) if anim=='hit' else 0.
        root=(self.CX-9*hurt+peak*(11 if f.level==1 or dash else 4),
              self.GROUND-f.shoulder + (1.1*math.sin(a) if anim=='idle' else 0.) - (2.2*abs(math.sin(2*a)) if walk else 0.)
              + 5*prep - .40*f.shoulder*prep*(f.level>=4 and not dash) + dead*(f.shoulder-f.depth-3)*.85)
        H=f.half*(.67 if view=='front' else .79 if view=='quarter' else 1.)
        front=view=='front'; q=view=='quarter'
        basis=VIEWS[view]
        # Build the four legs from paired anatomical landmarks. Front view
        # has two symmetrical shoulders, not one "far" arm. In profile and
        # quarter, the depth of the *same* limb determines its draw order.
        # x is forward, z is lateral and h is height relative to the root.
        specs=[]
        def stance_width(fore):
            return (f.half*.38+f.fore*.45) if fore else f.half*.28
        # The closest planted forefoot defines the illustrated ground line.
        # Others recede on that same ground plane, rather than being assigned
        # arbitrary pixel offsets based on a near/far boolean.
        floor_depth=max(basis.depth(f.half*.63+f.fore*.24,sign*(stance_width(True)+f.fore*.12))
                        for sign in (-1,1))
        def ground_point(x,z,lift):
            px,py=basis.project(x,z,lift)
            return (self.CX+px,self.GROUND+py-basis.pitch*floor_depth)
        def root_point(x,z,h):
            px,py=basis.project(x,z,h)
            return (root[0]+px,root[1]+py)
        for sign in (-1,1):
            for fore in (False,True):
                r=f.fore if fore else f.hind
                pr=paw_size(f,fore)
                sx=f.half*(.48 if fore else -.70)
                sz=sign*stance_width(fore)
                sh=r*.15 if fore else -f.depth*.22
                # The shoulders belong inside the torso. Feet are somewhat
                # wider and more forward; elbows fold back under the body.
                fx=f.half*(.63 if fore else -.73)+(r*.24 if fore else -r*.10)
                # Slight stagger of the support pair exposes the second paw
                # in profile without a material change. Both front legs
                # remain symmetrical laterally.
                if view!='front':fx-=sign*r*.13
                fz=sz+sign*r*.12
                lift=0.
                near=sign==1
                if walk:
                    fx,lift,_=sample_step(i/n+(.5 if near else 0)+(.5 if fore else 0),fx,
                        f.half*(.30 if anim=='walk' else .43),f.shoulder*(.17 if anim=='walk' else .29),stance=.61)
                if (strike or anim=='windup') and fore and (near or f.level>=4):
                    if f.level==1: fx+=peak*5
                    elif f.level>=4 and not dash:
                        fx+=peak*f.fore*.72-prep*f.fore*.48
                        lift+=prep*f.shoulder*.72 if t<.46 or anim=='windup' else 0
                    else:
                        fx+=peak*(f.half*.43+f.fore*.34); lift+=peak*f.shoulder*.40
                if dead: fx+=(-13 if not fore else 13)*dead
                top=root_point(sx,sz,sh)
                foot=ground_point(fx,fz,lift)
                # The wrist enters the paw above its metacarpal, not at its
                # forward claw tips or under its sole.
                sole=pr*basis.pitch*(1.31*basis.sin+.83*basis.cos)
                dx,dy=basis.project(-pr*.10,0.,pr*.49)
                ankle=(foot[0]+dx,foot[1]+dy-sole)
                # Bend in anatomical forward/lateral coordinates, not by
                # guessing which half of the canvas a limb occupies.
                bx,bdy=basis.project((-r*.32 if fore else r*.51),sign*r*.09)
                elbow=((top[0]+ankle[0])*.5+bx,(top[1]+ankle[1])*.5+bdy)
                name=('near_' if near else 'far_')+('fore' if fore else 'hind')
                specs.append((basis.depth(sx,sz),name,top,elbow,ankle,foot,fore,near))
        self.tail(c,(root[0]+(H*.20 if front else -H*.82),root[1]+f.depth*.20),-(5-.6*f.level)*math.sin(a)-dead*10,view)
        # Depth buckets are stable across gait samples. In front, both hind
        # legs recede behind the torso, both forelegs are in front. In other
        # views the far flank recedes behind it. Distal forelimbs that lift
        # in front of the muzzle receive their own foreground paint group.
        behind=[]; ahead=[]
        for spec in sorted(specs):
            _,name,top,elbow,ankle,foot,fore,near=spec
            (behind if (not fore if front else not near) else ahead).append(spec)
        def paint(spec):
            _,name,top,elbow,ankle,foot,fore,near=spec
            self.limb(c,name,top,elbow,ankle,foot,fore,view,charge)
        # Wings spread on windup and settle on recovery. They are visual
        # appendages, not extra collision bodies or a claim of flight AI.
        spread=max(.10,min(1.,.66+.32*prep+.18*peak-.56*dead+.06*math.sin(a)))
        flap=(.075*math.sin(a) if walk else .035*math.sin(a))+.13*prep-.12*peak-.15*dead
        self.wing(c,root,view,-1,spread,flap)
        for spec in behind:paint(spec)
        self.torso(c,root,view)
        self.wing(c,root,view,1,spread,flap)
        hx=root[0]+(0 if front else H*.65 if q else H*.90)+(0 if front else peak*(8 if f.level==1 or dash else 3))
        hy=root[1]-f.depth*.48+f.fore*.35*(f.level-1)/3-5*prep-3*(anim=='notice')+dead*4-(f.depth*.72 if f.level==5 else 0.)
        if f.level==5:
            # The mature dragon lifts its head on a distinct neck, instead
            # of scaling the infant's face on top of a pair of paws.
            nx=hx-(0 if front else f.head*.40)
            ny=hy+f.head*.54
            with c.part('neck',at=(nx,ny),parent='torso',key=('neck',view)):
                h=f.head
                smooth(c,[(-h*.61,-h*.48),(-h*.69,h*.13),(-h*.64,h*.71),
                          (-h*.27,h*.98),(h*.33,h*.89),(h*.64,h*.35),
                          (h*.60,-h*.39),(h*.12,-h*.62)],SKIN,INK,2.0)
                dx=0 if front else h*.25
                smooth(c,[(dx-h*.30,-h*.33),(dx-h*.43,h*.16),
                          (dx-h*.40,h*.68),(dx,h*.87),(dx+h*.36,h*.67),
                          (dx+h*.37,h*.16),(dx+h*.27,-h*.35)],BELLY,None)
                for u in (.08,.34,.59):
                    c.spline_line([(dx-h*.32,h*u),(dx,h*(u+.13)),(dx+h*.32,h*u)],'#bba18c',1.7,steps=8)
        for spec in ahead:paint(spec)
        self.head(c,(hx,hy),view,peak if f.level==1 or dash else .23*peak,
                  anim in ('hit','death') or anim=='idle' and i==6, anim=='notice')
        # Head may occlude upper shoulder, but a lifted paw in front of the
        # muzzle must occlude the face. Move only distal forearm/paw tracks,
        # and only when their anatomical pose puts them in that foreground.
        if strike or anim=='windup':
            names={spec[1] for spec in ahead if spec[6] and spec[5][1] < hy+f.head*1.10}
            lifted=[op for op in c.ops if any(op.name in (name+'_lower',name+'_paw',name+'_charge') for name in names)]
            if lifted:
                c.ops=[op for op in c.ops if not any(op is x for x in lifted)]+lifted
        if f.level>=3 and (charge or f.level>=4 and anim=='idle'):
            with c.part('crest_charge',at=(root[0],root[1]-f.depth),parent='torso',key=('crest_charge',i%3,view)):
                z=(i%3-1)*5
                arc(c,[(-H*.8,0),(-H*.55,-f.spine-z),(-H*.10,-f.spine*.6),(H*.17,-f.spine-5),(H*.49,-f.spine*.45)],1.6)
                if f.level>=4:
                    # Broken electric halo along the spines, not a featureless
                    # circular aura. Jitter within the pose loop.
                    arc(c,[(-H*.92,-f.spine*.25),(-H*1.12,-f.spine*.65),(-H*.98,-f.spine*.83),(-H*.81,-f.spine*1.22-z),(-H*.57,-f.spine*1.05),(-H*.40,-f.spine*1.13),(-H*.31,-f.spine*.98),(H*.03,-f.spine*1.30),(H*.20,-f.spine*1.09),(H*.41,-f.spine*.91),(H*.66,-f.spine*.98-z)],1.5)
        if impact and f.level>=3 and view=='side':
            x=self.CX+H*.7
            with c.part('strike_arc',at=(x,self.GROUND-4),key=('strike_arc',dash,f.level)):
                reach={3:60,4:120,5:195}[f.level]
                if f.level>=4 and not dash:
                    arc(c,[(-reach*.85,-2),(-reach*.58,-16),(-reach*.27,-3),(0,-23),(reach*.35,-4),(reach*.60,-29),(reach,-1)],3.0)
                    for u in (-.62,-.18,.36,.77):
                        arc(c,[(reach*u,-4),(reach*(u+.065),-19),(reach*(u+.02),-30),(reach*(u+.12),-43)],1.15)
                else:
                    arc(c,[(0,-f.shoulder*.40),(reach*.37,-f.shoulder*.65),(reach*.59,-f.shoulder*.38),(reach*.85,-f.shoulder*.52),(reach,-7)],2.1)
        return c

    def render_frame(self,anim,i,n):
        if anim=='turnaround':
            view='front' if i==2 else 'quarter' if i in (1,3) else 'side'
            im=self.scene('idle',0,8,view).finish()
            return reflect(self,im) if i<2 else im
        return self.scene(anim,i,n).finish()

    def render(self,out_dir,**opts):
        out_dir=Path(out_dir); out_dir.mkdir(parents=True,exist_ok=True)
        transform={}
        out=build_sheet(target=self.TARGET_NAME,rows=ROWS,render_fn=self.render_frame,
            out_dir=out_dir,frame_size=self.FRAME_SIZE,auto_crop=False,actor_metadata=self.ACTOR_METADATA,
            body_metrics_fn=lambda w,h:body_metrics_for_box(self.BODY_BOX,w,h),
            animation_key_map={name:name for name,_,_ in ROWS},pose_bodies='authored',
            parts=True,frame_transform_out=transform,tween_rows=TWEENS)
        parts=publish_rig_flipbook(self.TARGET_NAME,ROWS,self.render_frame,out,transform,
            out_dir,tween_rows=TWEENS,require_parts=True)
        return [out[k] for k in ('spritesheet','yaml','ron','actor','preview','canonical','canonical_transparent') if out.get(k)]+list(parts.values())


ARTS = [PowerCreep(f) for f in FORMS]
TARGETS = {a.TARGET_NAME: {'render': a.render, 'actor_metadata': a.ACTOR_METADATA} for a in ARTS}
