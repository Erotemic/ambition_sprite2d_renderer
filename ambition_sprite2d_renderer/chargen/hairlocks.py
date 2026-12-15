"""Scalp-attached, overlapping stylized hair locks.

Controls are in skull-relative space (transverse, crown fraction, forward).
The same lock is projected for every facing; projected widths are the
silhouette of rounded, tapering clumps. The cap remains a close scalp shell;
rear clumps are painted behind it and visible clumps in depth order over it.
Styles are collections of reusable curves, not separate view drawings.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
from ..core.curves import bezier_path
from .svgout import shade, light, mix
from .geometry import gauss, lerp, smoothstep as smoothstep_local

@dataclass(frozen=True)
class Lock:
    points: tuple[tuple[float,float,float], ...]
    radius: float
    silver: bool = False
    def mirror(self):
        return Lock(tuple((-x,y,z) for x,y,z in self.points),self.radius,self.silver)

def L(a,b,c,d,r,s=False): return Lock((a,b,c,d),r,s)
def W(points,r,s=False): return Lock(tuple(points),r,s)

# Root, crest, turn, taper. The ends are allowed to leave the scalp.
# Front curls sweep toward the sides; temple and nape curls flow backward.
_CROWN=(
    # Hairline to back-of-crown. Long, swept S-curves share a coherent part.
    W(((.14,.18,.35),(.20,-.015,.29),(.06,-.105,.12),(-.15,-.095,-.035),
       (-.34,-.065,-.17),(-.48,.015,-.30),(-.53,.10,-.42)),.114,True),
    W(((.26,.24,.29),(.39,.01,.29),(.48,-.08,.02),(.45,.00,-.19),
       (.42,.07,-.31),(.48,.11,-.44),(.56,.08,-.48)),.103),
    W(((-.015,.23,.35),(-.23,.02,.32),(-.43,.04,.19),(-.48,.16,-.01),
       (-.53,.28,-.19),(-.55,.21,-.33),(-.60,.17,-.38)),.108),
    L((.04,.065,.10),(.17,-.145,-.05),(.40,-.09,-.42),(.35,.13,-.54),.108),
    L((-.12,.08,.04),(-.28,-.12,-.09),(-.48,-.045,-.32),(-.39,.15,-.52),.101),
)
_SIDE=(
    W(((.32,.23,.21),(.49,.16,.13),(.53,.25,-.12),(.52,.39,-.24),
       (.53,.44,-.31),(.63,.34,-.42),(.62,.27,-.45)),.094),
    W(((.35,.36,.11),(.48,.32,.02),(.52,.47,-.19),(.48,.56,-.34),
       (.48,.64,-.44),(.59,.55,-.48),(.60,.46,-.53)),.107,True),
    W(((.31,.48,-.11),(.45,.46,-.23),(.50,.65,-.39),(.39,.75,-.45),
       (.32,.82,-.47),(.43,.85,-.56),(.53,.77,-.60)),.105),
    L((.22,.57,-.27),(.36,.63,-.40),(.31,.86,-.49),(.19,.89,-.56),.096),
)
_REAR=(
    W(((.06,.03,-.29),(.22,.12,-.51),(.39,.28,-.59),(.35,.47,-.56),
       (.31,.63,-.58),(.37,.63,-.65),(.47,.58,-.64)),.105),
    W(((.02,.11,-.37),(.08,.30,-.55),(.20,.53,-.59),(.14,.73,-.51),
       (.12,.85,-.51),(.22,.91,-.59),(.30,.86,-.60)),.117),
    L((.26,.31,-.32),(.40,.43,-.49),(.36,.69,-.53),(.22,.86,-.51),.105),
)

# Secondary frontal locks grow from the short side of a swept part. They
# share the same skull-relative coordinates, pigment and projection as the
# primary sweep. They are optional, not character-specific geometry.
_COUNTER_SWEEP=(
    W(((.15,.22,.33),(.27,.10,.38),(.39,.09,.31),(.46,.19,.20),
       (.53,.23,.09),(.57,.17,-.04),(.58,.22,-.15)),.105),
    W(((.25,.25,.30),(.38,.19,.27),(.45,.26,.21),(.50,.31,.12),
       (.56,.35,.03),(.56,.32,-.08),(.57,.29,-.15)),.081),
)

# A central overlapping lock prevents a symmetric seam splitting the nape.
_NAPE_SWEEP=(
    W(((-.075,.16,-.35),(-.12,.35,-.51),(.04,.49,-.58),(.11,.61,-.58),
       (.17,.73,-.57),(.055,.82,-.54),(-.09,.83,-.56)),.101),
)

# The accent locks form a reusable, feathered swept-wave variant. They have
# independent 3D paths: lifted forelock, outward crest, temple and nape curls.
# Avoid duplicating the same silhouette on every clump.
_FEATHER_CROWN=(
    W(((.075,.17,.35),(.025,-.01,.43),(-.12,-.14,.37),(-.25,-.125,.21),
       (-.36,-.12,.08),(-.40,-.16,-.035),(-.32,-.19,-.11)),.067),
    W(((.19,.16,.26),(.26,-.065,.21),(.38,-.125,.10),(.42,-.065,-.09),
       (.47,.01,-.18),(.55,-.015,-.24),(.54,-.10,-.30)),.069),
    W(((-.15,.16,.24),(-.35,.08,.26),(-.49,.10,.18),(-.56,.05,.06),
       (-.66,-.015,-.01),(-.62,-.11,-.08),(-.48,-.10,-.14)),.068),
    L((.22,.22,.28),(.37,.10,.34),(.51,.22,.21),(.59,.13,.10),.068),
    L((-.10,.07,-.14),(-.18,-.10,-.25),(-.40,-.10,-.44),(-.48,.025,-.51),.062),
)
_FEATHER_SIDE=(
    W(((.36,.25,.12),(.49,.23,-.05),(.56,.32,-.18),(.59,.39,-.27),
       (.67,.42,-.36),(.72,.30,-.42),(.64,.24,-.47)),.071),
    W(((.34,.37,.02),(.49,.36,-.10),(.56,.48,-.28),(.56,.55,-.35),
       (.60,.62,-.43),(.70,.51,-.48),(.63,.45,-.51)),.072,True),
    W(((.30,.51,-.15),(.43,.50,-.25),(.54,.60,-.37),(.53,.73,-.45),
       (.52,.84,-.54),(.67,.78,-.59),(.65,.68,-.62)),.068),
    L((.29,.60,-.29),(.38,.71,-.40),(.44,.88,-.53),(.55,.83,-.62),.058),
)
_FEATHER_REAR=(
    W(((.04,.15,-.34),(.18,.26,-.53),(.26,.42,-.60),(.25,.56,-.60),
       (.24,.71,-.65),(.40,.74,-.67),(.43,.64,-.63)),.072),
    W(((.12,.30,-.42),(.17,.51,-.57),(.08,.71,-.55),(.15,.81,-.58),
       (.24,.91,-.65),(.33,.88,-.65),(.31,.77,-.63)),.064),
)

# Compact wave paths are a second, reusable layout for the swept family.
# Shorter side curls turn at different heights and depths; the rear is a
# staggered set of descending locks instead of a stack of mirrored S curves.
_COMPACT_CROWN=(
    W(((.20,.18,.32),(.16,-.025,.37),(-.04,-.105,.35),(-.22,-.09,.29),
       (-.34,-.07,.27),(-.49,.035,.18),(-.50,.085,.10)),.114,True),
    W(((.26,.24,.29),(.32,.015,.32),(.42,-.045,.20),(.46,.005,.03),
       (.49,.04,-.09),(.59,.095,-.21),(.54,.015,-.30)),.103),
    W(((-.015,.23,.35),(-.20,.025,.34),(-.36,.04,.27),(-.45,.13,.13),
       (-.53,.20,.02),(-.62,.18,-.10),(-.59,.09,-.18)),.108),
    L((.04,.065,.10),(.16,-.11,-.02),(.35,-.075,-.35),(.32,.15,-.49),.108),
    L((-.12,.08,.04),(-.26,-.10,-.07),(-.42,-.015,-.30),(-.32,.17,-.51),.101),
)
_COMPACT_SIDE=(
    W(((.32,.23,.21),(.44,.12,.19),(.53,.20,.045),(.53,.29,-.095),
       (.56,.33,-.15),(.68,.26,-.21),(.62,.16,-.24)),.094),
    W(((.35,.36,.11),(.48,.30,.055),(.54,.39,-.04),(.53,.47,-.15),
       (.55,.53,-.23),(.65,.53,-.32),(.61,.41,-.36)),.107,True),
    W(((.31,.48,-.11),(.43,.43,-.21),(.48,.61,-.32),(.43,.70,-.38),
       (.39,.80,-.45),(.54,.81,-.55),(.57,.69,-.55)),.105),
    L((.22,.57,-.27),(.36,.65,-.42),(.32,.85,-.48),(.20,.85,-.55),.096),
)
_COMPACT_SIDE_L=(
    W(((-.32,.23,.21),(-.46,.16,.22),(-.52,.18,.09),(-.54,.24,-.035),
       (-.64,.28,-.16),(-.69,.19,-.19),(-.59,.11,-.23)),.094),
    W(((-.35,.36,.11),(-.49,.32,.09),(-.54,.43,-.04),(-.52,.48,-.17),
       (-.57,.53,-.24),(-.67,.43,-.32),(-.62,.37,-.35)),.107,True),
    W(((-.31,.48,-.11),(-.44,.51,-.22),(-.48,.62,-.29),(-.42,.74,-.38),
       (-.43,.81,-.46),(-.58,.75,-.54),(-.56,.65,-.57)),.105),
    L((-.22,.57,-.27),(-.33,.66,-.43),(-.29,.83,-.54),(-.19,.88,-.54),.096),
)
_COMPACT_REAR=(
    W(((.06,.03,-.29),(.16,.14,-.47),(.27,.27,-.56),(.30,.41,-.59),
       (.34,.52,-.60),(.45,.57,-.62),(.46,.47,-.63)),.105),
    W(((.02,.11,-.37),(.055,.30,-.55),(.12,.44,-.61),(.19,.53,-.62),
       (.29,.61,-.65),(.36,.68,-.64),(.37,.59,-.65)),.117),
    L((.26,.31,-.32),(.40,.43,-.48),(.39,.65,-.53),(.32,.76,-.53),.105),
)
_COMPACT_REAR_L=(
    W(((-.06,.03,-.29),(-.19,.13,-.49),(-.29,.26,-.57),(-.29,.40,-.60),
       (-.28,.53,-.62),(-.42,.59,-.63),(-.45,.51,-.63)),.105),
    W(((-.02,.11,-.37),(-.06,.27,-.55),(-.14,.44,-.62),(-.17,.58,-.62),
       (-.22,.69,-.62),(-.35,.75,-.62),(-.38,.65,-.64)),.117),
    L((-.26,.31,-.32),(-.40,.46,-.49),(-.38,.65,-.54),(-.35,.77,-.57),.105),
)
_COMPACT_ACCENT_CROWN=(
    W(((.075,.17,.35),(-.015,-.015,.36),(-.14,-.065,.30),(-.23,-.06,.18),
       (-.33,-.06,.10),(-.46,-.045,.01),(-.43,-.01,-.10)),.067),
    W(((.19,.16,.26),(.26,-.035,.25),(.34,-.07,.14),(.41,-.025,.015),
       (.49,.015,-.08),(.58,.015,-.18),(.52,-.025,-.24)),.069),
    W(((-.15,.16,.24),(-.32,.085,.28),(-.47,.10,.20),(-.53,.11,.075),
       (-.64,.14,-.025),(-.66,.035,-.075),(-.55,.025,-.15)),.068),
    L((.22,.22,.28),(.36,.09,.32),(.47,.18,.20),(.51,.10,.13),.068),
    L((-.10,.07,-.14),(-.18,-.06,-.24),(-.32,.015,-.42),(-.38,.12,-.51),.062),
)
_COMPACT_ACCENT_SIDE=(
    W(((.36,.25,.12),(.49,.23,.035),(.54,.32,-.08),(.59,.38,-.16),
       (.67,.40,-.21),(.70,.30,-.25),(.62,.26,-.32)),.071),
    W(((.34,.37,.02),(.48,.38,-.06),(.53,.48,-.17),(.54,.54,-.25),
       (.58,.62,-.32),(.65,.58,-.41),(.64,.48,-.45)),.072,True),
    W(((.30,.51,-.15),(.43,.51,-.23),(.50,.61,-.33),(.49,.70,-.41),
       (.50,.79,-.48),(.61,.74,-.55),(.56,.66,-.58)),.068),
    L((.29,.60,-.29),(.38,.71,-.40),(.40,.83,-.50),(.49,.79,-.55),.058),
)
_COMPACT_ACCENT_REAR=(
    W(((.04,.15,-.34),(.15,.27,-.52),(.21,.39,-.63),(.21,.51,-.64),
       (.23,.63,-.64),(.33,.69,-.65),(.38,.61,-.65)),.072),
    W(((.12,.30,-.42),(.17,.46,-.57),(.19,.58,-.61),(.18,.68,-.61),
       (.21,.78,-.62),(.26,.80,-.63),(.28,.74,-.63)),.064),
)

# A small number of scalp-following connectors occupy the diagonal gap
# between the temple and nape fans. They are intentionally staggered and
# have no mirrored crossings at the median plane.
_INTERLEAVE_TRANSITIONS=(
    W(((.14,.075,-.25),(.27,.12,-.41),(.40,.22,-.49),(.43,.35,-.50),
       (.46,.45,-.52),(.56,.51,-.53),(.57,.42,-.56)),.093),
    W(((.27,.14,-.12),(.42,.19,-.23),(.48,.29,-.34),(.49,.38,-.42),
       (.51,.45,-.45),(.60,.49,-.48),(.59,.40,-.50)),.081),
    W(((-.12,.07,-.25),(-.24,.12,-.42),(-.37,.22,-.51),(-.42,.36,-.53),
       (-.44,.48,-.55),(-.56,.55,-.56),(-.58,.47,-.57)),.094),
    W(((-.27,.14,-.12),(-.40,.19,-.25),(-.49,.30,-.34),(-.50,.42,-.40),
       (-.55,.50,-.45),(-.62,.47,-.50),(-.59,.38,-.52)),.083),
)

_COMPACT_NAPE=(
    W(((-.075,.16,-.35),(-.045,.35,-.52),(.10,.49,-.60),(.14,.60,-.61),
       (.12,.73,-.62),(-.01,.85,-.60),(-.13,.80,-.59)),.112),
)

def _blend_locks(a,b,t):
    return tuple(Lock(tuple(tuple(lerp(x,y,t) for x,y in zip(p,q))
                                for p,q in zip(k.points,l.points)),
                      lerp(k.radius,l.radius,t),k.silver)
                 for k,l in zip(a,b))

def style_locks(cut, part_fill=0., nape_fill=0., feather=0., interweave=0.):
    if cut=='swept_waves':
        extra=tuple(Lock(k.points,k.radius*part_fill,k.silver) for k in _COUNTER_SWEEP) if part_fill>0. else ()
        nape=tuple(Lock(k.points,k.radius*nape_fill,k.silver) for k in _NAPE_SWEEP) if nape_fill>0. else ()
        crown = _CROWN
        if feather>0.:
            # Redirect the lead wave toward the back of the skull; a lifted
            # quiff rather than a broad transverse band across the forehead.
            lead = ((.14,.18,.35),(.17,-.01,.43),(.10,-.17,.36),(-.03,-.16,.16),
                    (-.11,-.18,.03),(-.24,-.11,-.02),(-.28,-.045,-.09))
            first=crown[0]
            crown=(Lock(tuple(tuple(lerp(a,b,feather) for a,b in zip(q,r)) for q,r in zip(first.points,lead)),first.radius,first.silver),)+crown[1:]
        sides = _SIDE+tuple(k.mirror() for k in _SIDE)
        rear = _REAR+tuple(k.mirror() for k in _REAR)
        if interweave>0.:
            crown=_blend_locks(crown,_COMPACT_CROWN,interweave)
            sides=_blend_locks(sides,_COMPACT_SIDE+_COMPACT_SIDE_L,interweave)
            rear=_blend_locks(rear,_COMPACT_REAR+_COMPACT_REAR_L,interweave)
        transitions=tuple(Lock(k.points,k.radius*interweave,k.silver) for k in _INTERLEAVE_TRANSITIONS) if interweave>0. else ()
        if interweave>0. and nape_fill>0.:
            nape=tuple(Lock(k.points,k.radius*nape_fill,k.silver)
                       for k in _blend_locks(_NAPE_SWEEP,_COMPACT_NAPE,interweave))
        primary=crown+extra+sides+rear+nape+transitions
        if feather<=0.: return primary
        ac=_blend_locks(_FEATHER_CROWN,_COMPACT_ACCENT_CROWN,interweave) if interweave else _FEATHER_CROWN
        side=_blend_locks(_FEATHER_SIDE,_COMPACT_ACCENT_SIDE,interweave) if interweave else _FEATHER_SIDE
        ar=_blend_locks(_FEATHER_REAR,_COMPACT_ACCENT_REAR,interweave) if interweave else _FEATHER_REAR
        accents=ac+side+tuple(k.mirror() for k in side)+ar+tuple(k.mirror() for k in ar)
        # Rear accent curls are supporting strands, not competing primary
        # ribbons; narrow them while leaving their roots under the rear locks.
        nr=2*len(ar)
        return primary+tuple(Lock(k.points,k.radius*feather*(1.-.55*interweave if i>=len(accents)-nr else 1.),k.silver)
                             for i,k in enumerate(accents))
    if cut in ('short','pixie','side_part','undercut','pompadour','slicked_back','center_part'):
        if cut=='slicked_back':
            # No downward fringe: the forelock travels back from the root.
            top=(L((.04,.16,.37),(.09,.03,.29),(.14,.015,-.02),(.13,.18,-.30),.068),
                 L((.20,.19,.31),(.27,.09,.24),(.28,.07,-.12),(.25,.27,-.34),.066))
        elif cut=='center_part':
            top=(L((.015,.14,.35),(.12,.01,.34),(.28,.045,.29),(.35,.24,.14),.082),
                 L((.035,.09,.17),(.17,.015,.13),(.30,.08,.06),(.34,.26,-.12),.078))
        elif cut=='pompadour':
            top=(L((.07,.18,.39),(.13,-.14,.44),(.16,-.14,.13),(.13,.12,-.22),.092),
                 L((.22,.20,.32),(.28,-.07,.34),(.32,-.065,.02),(.30,.19,-.26),.085))
        else:
            top=(L((.09,.20,.37),(.12,.02,.38),(-.06,-.045,.35),(-.23,.14,.37),.092),
                 L((.18,.17,.30),(.19,.02,.28),(-.03,-.045,.23),(-.31,.12,.21),.085),
                 L((.14,.11,.09),(.14,-.035,.04),(-.06,-.04,-.06),(-.30,.15,-.08),.085))
        if cut in ('short','center_part','pompadour','slicked_back'):
            return top+tuple(k.mirror() for k in top)
        return top
    return ()


def _ribbon(points, radii, start=0, stop=None, shift=0., width=1., taper=False):
    """Outline of a rounded screen projection of one tapered volume."""
    stop=len(points) if stop is None else stop
    left=[];right=[]
    for i in range(start,stop):
        a,b=points[max(0,i-1)],points[min(len(points)-1,i+1)]
        dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy)
        if length<1e-7: continue
        nx,ny=-dy/length,dx/length
        x,y=points[i];r=radii[i]
        u=(i-start)/max(1,stop-start-1)
        w=width*(max(0.,math.sin(math.pi*u))**.55 if taper else 1.)
        left.append((x+(shift+w)*r*nx,y+(shift+w)*r*ny))
        right.append((x+(shift-w)*r*nx,y+(shift-w)*r*ny))
    return left+right[::-1]


# These short curls are a generic swept-wave crown accent family. Each
# starts inside the supporting shell and leaves it in a different direction.
_SPRING_CROWN = (
    # The arch leaves the part obliquely, then hooks around its neighbors.
    # Apex heights are intentionally close to the primary swept crown.
    W(((.06,.075,.24),(-.03,-.15,.33),(-.18,-.35,.27),(-.30,-.25,.18),
       (-.38,-.19,.14),(-.40,-.28,.08),(-.32,-.32,.06)),.105),
    W(((-.19,.10,.13),(-.30,-.10,.17),(-.43,-.26,.09),(-.48,-.19,-.01),
       (-.53,-.12,-.08),(-.59,-.22,-.15),(-.50,-.28,-.19)),.093),
    W(((.20,.13,.12),(.34,-.12,.15),(.45,-.30,.04),(.48,-.19,-.055),
       (.51,-.13,-.12),(.62,-.19,-.16),(.57,-.28,-.18)),.090),
    W(((-.025,.06,-.13),(.04,-.13,-.22),(.14,-.37,-.29),(.24,-.26,-.33),
       (.29,-.18,-.40),(.34,-.26,-.43),(.27,-.32,-.38)),.099),
)

def lock_pigment(h,k,color,swept,definition):
    """Stable pigment, shared between ribbon and volumetric rendering."""
    silver=k.silver and h.streak_color
    base=color
    if not swept:base=mix(color,light(color,.12),definition*.30)
    gray=0.
    if h.gray_amount:
        # Stable material per lock, based on root/crest coordinates.
        x0,f0,z0=k.points[0];temple=smoothstep_local(.15,.39,abs(x0))*smoothstep_local(.15,.42,f0)
        variation=.5+.5*math.sin(19.*abs(x0)+13.*f0+8.*z0)
        gray=h.gray_amount*(.09+.19*variation+.67*h.gray_temples*temple)
        if k.silver:gray=max(gray,h.gray_amount*.40)
        # Leave ordinary locks brown and concentrate muted silver in
        # selected temple/crest locks. No isolated white pigment.
        selected=h.gray_amount*(.025+.13*variation+.90*h.gray_temples*temple)
        if k.silver: selected=max(selected,h.gray_amount*.72)
        gray=lerp(gray,selected,h.gray_contrast)
        # A gray-marked crown lock can be blended into adjacent brown
        # locks without dulling the naturally gray temples.
        if swept and k.silver:
            gray*=lerp(h.gray_crown,1.,smoothstep_local(.20,.34,f0))
        gray_color=mix('#958b87','#a99f98',h.gray_contrast)
        gray_color=mix(gray_color,'#c6bfba',h.gray_lightness)
        base=mix(base,gray_color,min(.94,gray))
    return base,gray,silver


def _rim_y(scalp, margin, angle):
    """Lowest covered height at this actual scalp angle."""
    lo,hi=scalp.top,scalp.bottom
    if margin(angle,hi)>=0.: return hi
    for _ in range(18):
        mid=(lo+hi)*.5
        if margin(angle,mid)>=0.:lo=mid
        else:hi=mid
    return lo


def _anchor_frontal_root(controls,scalp,margin,hh,amount):
    """Sink the start of an anterior lock into covered scalp, not skin.

    Keep the free curl and its handedness, and blend the root correction
    into only the first two Bezier handles. Operate in anatomical space.
    """
    x,y,z=controls[0]; sec=scalp.section(y)
    a=math.degrees(math.atan2((x-sec.cl)/max(sec.rx,.05),
                             (z-sec.cz)/max(sec.rzf,.05)))
    if abs(a)>83. or z<sec.cz: return
    rim=_rim_y(scalp,margin,a)
    target_y=max(scalp.top+.012*hh,min(y,rim-.045*hh))
    target=scalp.point(a,target_y,out=-.020*hh)
    delta=tuple((b-a)*amount for a,b in zip(controls[0],target))
    for i,w in enumerate((1.,.67,.23)):
        controls[i]=tuple(p+w*d for p,d in zip(controls[i],delta))


def _frontal_supports(fig,view,scalp,margin,lateral,amount):
    """Compact scalp-following waves supporting the parted crown.

    Each cubic is in angular, rim-relative height, and outward distance
    coordinates. The ends are buried, the middle follows the actual scalp,
    and every facing uses the identical anatomical path. These are under-
    locks, not a second tall crest or view-specific gap patches.
    """
    hh=fig.hh
    patterns=(
        ((-9,.085,-.021),(3,.058,.036),(20,.015,.039),(33,.018,-.012),.041),
        ((17,.115,-.018),(29,.071,.048),(42,.028,.046),(54,.021,-.010),.047),
        ((39,.135,-.019),(53,.091,.049),(65,.039,.037),(75,.027,-.010),.045),
        ((-15,.112,-.019),(-28,.075,.042),(-43,.017,.047),(-57,.019,-.012),.043),
        ((-41,.124,-.019),(-53,.081,.038),(-65,.034,.041),(-76,.025,-.012),.039),
    )
    # Staggered, shallow upper-shell bridges between the raised arches.
    # Their bases and ends are sunk into the shell, rather than sprouting
    # from the exposed forehead or floating over the part.
    bridges=(
        ((6,.115,-.019),(31,.052,.115),(56,.067,.113),(74,.139,-.020),.058),
        ((45,.132,-.020),(76,.050,.100),(108,.060,.105),(131,.155,-.017),.053),
        ((-8,.113,-.020),(-35,.046,.093),(-55,.081,.100),(-83,.159,-.016),.051),
    )
    for pattern, upper in [(p,False) for p in patterns]+[(p,True) for p in bridges]:
        p0,p1,p2,p3,r=pattern
        path=[]; radii=[]
        for i in range(25):
            u=i/24; v=1.-u
            a,h,d=(v**3*x+3*v*v*u*y+3*v*u*u*z+u**3*w
                    for x,y,z,w in zip(p0,p1,p2,p3))
            a*=lateral
            rim=_rim_y(scalp,margin,a)
            y=(scalp.top+h*hh if upper else
               max(scalp.top+.008*hh,rim-h*hh))
            if upper: y=min(y,rim-.025*hh)
            path.append(scalp.point(a,y,out=d*hh*amount))
            radii.append(hh*r*amount*(.34+.66*math.sin(math.pi*u)**.72)
                         *(1.-.91*smoothstep_local(.68,1.,u)))
        points=[view.project(q) for q in path]
        depth=sum(view.depth(q) for q in path)/len(path)
        # Pigment uses an anatomical root, like the other swept waves.
        lock=Lock(((p0[0]/140,.08 if upper else .16,.30),),r,False)
        yield depth,lock,points,radii,path


def _seat_fringe(path,scalp,margin,hh,amount):
    """Keep forehead-facing waves seated at the scalp's rim.

    A free curl can arc upward near the crown, but a frontal lock close to
    the rim should not hang as an isolated handle in front of the forehead.
    Clamp its stand-off smoothly in anatomical space, not per facing.
    """
    result=[]
    for x,y,z in path:
        sec=scalp.section(y)
        if y<scalp.top+.045*hh or z<sec.cz:
            result.append((x,y,z));continue
        sq=sec.sq*.5
        sa=math.copysign(abs((x-sec.cl)/max(sec.rx,.05))**sq,x-sec.cl)
        ca=abs((z-sec.cz)/max(sec.rzf,.05))**sq
        a=math.degrees(math.atan2(sa,ca))
        gate=(1.-smoothstep_local(52.,79.,abs(a)))
        rim=_rim_y(scalp,margin,a)
        gate*=smoothstep_local(rim-.19*hh,rim-.075*hh,y)
        if gate<=0.:
            result.append((x,y,z));continue
        target_y=min(y,rim+.006*hh)
        q=scalp.point(a,target_y,out=.019*hh)
        # Never pull a buried lock forward; only shorten excessive stand-off.
        radial=(math.sin(math.radians(a)),math.cos(math.radians(a)))
        excess=max(0.,(x-q[0])*radial[0]+(z-q[2])*radial[1])
        w=amount*gate
        result.append((x-w*excess*radial[0],lerp(y,target_y,w),z-w*excess*radial[1]))
    return result


def _surface_wave(fig,view,scalp,margin,lateral,pattern,amount,silver=False):
    """A swept volume with buried ends and a scalp-relative crest.

    Coordinates are (angle, distance below crown in head heights,
    normal offset). The middle stays close to the local shell in all
    views. Angles can cross the rear median.
    """
    hh=fig.hh
    p0,p1,p2,p3,r=pattern
    path=[]; radii=[]
    for i in range(33):
        u=i/32.; v=1.-u
        a,f,d=(v**3*x+3*v*v*u*y+3*v*u*u*z+u**3*w
               for x,y,z,w in zip(p0,p1,p2,p3))
        a=(a*lateral+180.)%360.-180.
        rim=_rim_y(scalp,margin,a)
        y=max(scalp.top+.012*hh,min(scalp.top+f*hh,rim-.014*hh))
        path.append(scalp.point(a,y,out=d*hh*amount))
        radii.append(hh*r*amount*(.25+.75*math.sin(math.pi*u)**.7)
                     *(1.-.87*smoothstep_local(.68,1.,u)))
    points=[view.project(q) for q in path]
    depth=sum(view.depth(q) for q in path)/len(path)
    a=math.radians(p0[0]); root=(.24*math.sin(a),p0[1],.24*math.cos(a))
    return depth,Lock((root,),r,silver),points,radii,path


def _coverage_waves(fig,view,scalp,margin,lateral,split,rear):
    # Short, curved strands replace the oversized transverse silver bar.
    if split>0.:
        for pat,silver in (
            (((20,.135,-.025),(3,.042,.077),(-31,.055,.072),(-51,.225,-.018),.067),True),
            (((31,.155,-.023),(49,.066,.068),(75,.105,.071),(101,.25,-.014),.055),False),
            (((-15,.12,-.020),(-38,.087,.045),(-68,.135,.058),(-90,.27,-.017),.045),True),
            (((5,.095,-.018),(-7,.055,.044),(-37,.126,.046),(-50,.19,-.015),.039),False),
        ):
            yield _surface_wave(fig,view,scalp,margin,lateral,pat,split,silver)
    if rear>0.:
        # Staggered diagonal waves tile the upper/rear shell. The ends
        # return into the hair rather than exposing flat-ended curtains.
        patterns=(
            ((105,.115,-.019),(132,.075,.040),(157,.115,.052),(174,.26,-.016),.061),
            ((154,.095,-.020),(180,.070,.052),(206,.125,.054),(220,.27,-.018),.060),
            ((218,.105,-.020),(241,.100,.045),(255,.17,.048),(268,.32,-.018),.053),
            ((117,.23,-.020),(141,.185,.051),(167,.23,.055),(178,.41,-.015),.063),
            ((169,.205,-.018),(193,.16,.052),(213,.245,.062),(228,.42,-.018),.064),
            ((225,.24,-.020),(248,.215,.048),(265,.28,.050),(275,.45,-.018),.054),
            ((126,.39,-.020),(147,.32,.046),(171,.40,.051),(178,.59,-.018),.060),
            ((183,.365,-.020),(203,.32,.049),(220,.43,.053),(236,.61,-.019),.060),
            ((145,.56,-.020),(163,.51,.046),(185,.57,.044),(198,.73,-.016),.050),
            ((198,.535,-.019),(218,.505,.042),(239,.58,.050),(249,.75,-.016),.052),
        )
        for pat in patterns:
            yield _surface_wave(fig,view,scalp,margin,lateral,pat,rear)


def _crown_underlocks(fig,view,scalp,margin,lateral,amount):
    """Rooted short curls crossing the high posterior crown.

    Use the scalp's local radial and upward directions, so a top lock
    actually rises off the skull instead of emerging as a horizontal sheet.
    Their length and lift remain much smaller than the free silhouette curls.
    """
    hh=fig.hh
    for i,center in enumerate((85.,119.,155.,192.,230.,266.)):
        phase=math.sin(math.radians(center*3.3))
        controls=((center-24.,.045,-.026),(center-12.,.055,.068),
                  (center+16.+7.*phase,.145,.071),(center+24.+9.*phase,.29+.023*phase,-.009))
        path=[];radii=[]
        for j in range(27):
            u=j/26.;v=1.-u
            a,f,d=(v**3*x+3*v*v*u*y+3*v*u*u*z+u**3*w
                   for x,y,z,w in zip(*controls))
            a=(a*lateral+180.)%360.-180.
            rim=_rim_y(scalp,margin,a)
            y=max(scalp.top+.012*hh,min(rim-.014*hh,scalp.top+f*hh))
            x,y,z=scalp.point(a,y);sec=scalp.section(y)
            normal=(x-sec.cl,(y-(scalp.top+.38*hh))*.90,z-sec.cz)
            length=max(.001,math.sqrt(sum(q*q for q in normal)))
            path.append(tuple(q+d*hh*amount*n/length for q,n in zip((x,y,z),normal)))
            radii.append(hh*(.057+.006*phase)*amount*(.31+.69*math.sin(math.pi*u)**.73)
                         *(1.-.90*smoothstep_local(.72,1.,u)))
        points=[view.project(q) for q in path]
        depth=sum(view.depth(q) for q in path)/len(path)
        a=math.radians(center)
        yield depth,Lock(((.22*math.sin(a),.09,.22*math.cos(a)),),.057,False),points,radii,path


def _nape_underlocks(fig,view,scalp,margin,lateral,amount):
    """Short descending clumps cover the skull-shaped posterior rim.

    Root to tip curves use distance above the actual cut boundary, rather
    than an arbitrary skull-relative plane. The tips hang just below the
    hairline and curl outward. The long decorative locks remain above them.
    """
    hh=fig.hh
    for i,center in enumerate((145.,156.,170.,181.,194.,206.,217.)):
        phase=math.sin(math.radians(center*3.7))
        path=[];radii=[]
        controls=((center-5.,.36,-.018),(center-3.,.22,.052),
                  (center+3.+3.*phase,.085,.065),(center+4.+4.*phase,-.014-.010*phase,.010))
        for j in range(27):
            u=j/26.;v=1.-u
            a,f,d=(v**3*x+3*v*v*u*y+3*v*u*u*z+u**3*w
                   for x,y,z,w in zip(*controls))
            a=(max(142.,min(218.,a))*lateral+180.)%360.-180.
            rim=_rim_y(scalp,margin,a)
            y=max(scalp.top+.012*hh,min(scalp.bottom,rim-f*hh))
            path.append(scalp.point(a,y,out=d*hh*amount))
            radii.append(hh*(.060+.005*phase)*amount*(.34+.66*math.sin(math.pi*u)**.72)
                         *(1.-.86*smoothstep_local(.77,1.,u)))
        points=[view.project(q) for q in path]
        depth=sum(view.depth(q) for q in path)/len(path)
        a=math.radians(center)
        yield depth,Lock(((.28*math.sin(a),.48,.28*math.cos(a)),),.073,False),points,radii,path


def paint_locks(ctx,pt,far,cut,color,*,scalp=None,margin=None):
    fig,view=ctx.fig,ctx.view;h=fig.spec.hair;hh=fig.hh
    locks=style_locks(cut,h.part_fill,h.nape_fill,h.lock_feather,h.lock_interweave)
    if not locks or h.lock_definition<=0.: return
    if cut=='swept_waves' and h.crown_chaos>0.:
        locks+=tuple(Lock(k.points,k.radius*h.crown_chaos,k.silver) for k in _SPRING_CROWN)
    swept=cut=='swept_waves'; definition=h.lock_definition
    rx=max(k.rx for k in fig.skull.keys)/(.391*hh)
    rz=max(k.rzb for k in fig.skull.keys)/(.423*hh)
    volume=.66+.40*h.volume
    lateral=view.lateral if cut in ('swept_waves','side_part','pixie','undercut') else 1.
    curl=h.lock_curl
    items=[]
    for lock_index,k in enumerate(locks):
        spring = swept and h.crown_chaos>0. and lock_index>=len(locks)-len(_SPRING_CROWN)
        split=swept and scalp is not None and margin is not None and h.crown_lock_split
        # Replace the oversized transverse band, rather than paint over it.
        if split and lock_index==0 and split>=.97:
            continue
        # Reduce lift and breadth for closely cropped styles. The control
        # curve stays skull-relative, including the reflected handed part.
        strength=(.82+.25*curl) if swept else .40+.27*curl
        def world(q,i):
            x,f,z=q
            if not swept:
                # The underlying shell already defines the haircut. These
                # smaller clumps follow its crest, rather than making a wig.
                f=lerp(max(.015,f),f,strength)
                x*=.92; z*=.96
            elif i>0:
                f=lerp(max(f,.035),f,strength)
                # Settle lifted crown curves into the fuller supporting mass.
                f += .052*h.part_fill*gauss(f,-.035,.10)
            # Move frontal lock controls upward as a group. No change to
            # side or nape locks; the same 3D curves project into every view.
            f -= (.045 if spring else .14)*h.fringe_lift*smoothstep_local(.04,.29,z)*(1.-smoothstep_local(.30,.56,abs(x)))*(1.-smoothstep_local(.30,.55,f))
            return x*hh*rx*lateral*volume,fig.fy(f),z*hh*rz*volume
        # Modify the terminal handles of each existing curve, not the
        # number of segments. The existing taper reaches zero at the hook;
        # extending the path would move its widest section toward the tip.
        knots=list(k.points)
        # Turn the foremost spring back over the crown when the rooted
        # variant is enabled. The old across-forehead path was too nearly
        # end-on in one 3/4 view and read as an upright stray clump.
        if spring and h.crown_root_fill>0.:
            spring_id=lock_index-(len(locks)-len(_SPRING_CROWN))
            sweep={
                0:((.045,.075,.17),(.12,-.13,.15),(.22,-.27,.13),(.31,-.21,.11),
                   (.37,-.13,.10),(.41,-.19,.075),(.36,-.25,.055)),
                3:((-.025,.06,-.13),(-.07,-.12,-.17),(-.20,-.32,-.18),(-.31,-.22,-.19),
                   (-.36,-.15,-.21),(-.35,-.23,-.25),(-.27,-.27,-.26)),
            }.get(spring_id)
            if sweep is not None:
                knots=[tuple(lerp(a,b,h.crown_root_fill) for a,b in zip(q,t))
                       for q,t in zip(knots,sweep)]
        if swept and h.lock_feather>0. and not spring:
            # Vary the free lengths and bends, but not the rooted first
            # control. Use signed root coordinates so paired side locks
            # need not form a perfectly mirrored stack of waves.
            x0,f0,z0=knots[0]
            phase=math.sin(19.*x0+17.*f0+11.*z0)
            shortening=.24*h.lock_feather*(.5+.5*phase)*(1.-.65*h.lock_interweave)
            original=knots[:]
            for i in range(1,len(knots)):
                u=i/(len(knots)-1)
                q=tuple(lerp(a,b,shortening*u*u) for a,b in zip(original[i],original[i-1]))
                x,y,z=q
                bend=.035*h.lock_feather*phase*u*u
                knots[i]=(x,y+bend,z)
        if h.lock_tip_curl>0. and swept and not spring:
            x,f,z=knots[-1]
            radial=max(math.hypot(x,z),.001)
            phase=math.sin(13.*x+9.*f+7.*z)
            strength=h.lock_tip_curl*(.65+.35*abs(phase))*(1.-.40*h.lock_interweave)
            # Feathering also varies hook height, rather than hooking every
            # end upward by an identical amount.
            lift=1.-h.lock_feather*(.45-.50*phase)
            for idx,out,up in ((-2,.025,.005),(-1,.060,.070)):
                lx,ly,lz=knots[idx]
                knots[idx]=(lx+out*strength*x/radial,ly-up*strength*lift,lz+out*strength*z/radial)
        if swept and (h.crown_lift or h.crown_chaos) and not spring:
            # Crown roots are fixed, while free handles receive different
            # upward arches and lateral curls. Side and nape roots are not
            # affected. The phase is anatomical and independent of view.
            x0,f0,z0=k.points[0]
            crown=(1.-smoothstep_local(.16,.37,f0))
            phase=math.sin(23.*x0+17.*z0+11.*f0)
            for j in range(1,len(knots)):
                x,y,z=knots[j]; u=j/(len(knots)-1)
                gate=crown*(1.-smoothstep_local(.12,.37,y))
                arch=math.sin(math.pi*u)**.75
                lift=h.crown_lift*gate*(.13+.055*phase)*arch
                hook=h.crown_chaos*gate*(.040+.045*phase)*u*u
                bend=h.crown_chaos*gate*.065*phase*arch
                knots[j]=(x+bend,y-lift-hook,z-.045*h.crown_chaos*gate*phase*arch)
        if spring:
            # A few visible free curls must rise above the swept crown, not
            # merely sit on its surface. Different apex heights are stored
            # in the authored style curves, with this shared lift multiplier.
            for j,(x,y,z) in enumerate(knots):
                if j:
                    # The front crest should be lively, not four equally high
                    # stalks. Keep two secondary curls close to the crown.
                    spring_id=lock_index-(len(locks)-len(_SPRING_CROWN))
                    lift=(.76,.60,.67,.73)[spring_id]
                    lift*=1.-h.crown_root_fill*(.07,.12,.14,.10)[spring_id]
                    y*=lift*(.72+.28*h.crown_chaos) if y<0 else 1.
                    knots[j]=(x,y,z)
        controls=[world(q,i) for i,q in enumerate(knots)]
        # Curl interpolates the control handles toward their local chord;
        # the endpoints stay rooted and the same controls work across views.
        for j in range(0,len(controls)-1,3):
            a,b=controls[j],controls[j+3]
            weight=1. if spring else .55+.45*curl
            for q,u in ((1,1/3),(2,2/3)):
                chord=tuple(lerp(x,y,u) for x,y in zip(a,b))
                controls[j+q]=tuple(lerp(x,y,weight) for x,y in zip(chord,controls[j+q]))
        if swept and h.crown_root_fill>0. and scalp is not None and margin is not None:
            _anchor_frontal_root(controls,scalp,margin,hh,h.crown_root_fill)
        path=bezier_path(controls,samples=16)
        if split:
            path=_seat_fringe(path,scalp,margin,hh,split)
        points=[view.project(q) for q in path]
        length=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
        if length<hh*.045:continue
        radii=[]
        for i in range(len(points)):
            u=i/(len(points)-1)
            r=(.40*(1-u)+.94*math.sin(math.pi*u)**.72)*(1.-.88*smoothstep_local(.64,1.,u))*k.radius*hh*volume
            r*= (.63+.37*definition) if swept else .42+.37*definition
            # Make the crest slimmer and begin the taper earlier, without
            # globally shrinking the scalp or changing the lock trajectory.
            r*=h.lock_width*(1.-.48*h.lock_taper*smoothstep_local(.32,.92,u))
            if split and lock_index==0:
                r*=1.-split
            if spring and split:
                r*=1.-.22*split
            if swept and h.lock_interweave>0. and not spring:
                # A narrow entry into the supporting scalp avoids squared
                # root ends on locks seen from behind. The crest keeps its
                # original cross-section and the free end keeps its taper.
                r*=1.-.72*h.lock_interweave*(1.-smoothstep_local(0.,.19,u))
            if spring:
                # Fuller emerging shoulders, thin curled tips. This avoids
                # separated stalks without fattening the long side waves.
                r*=1.+.45*h.crown_root_fill*gauss(u,.32,.21)
            radii.append(r)
        # Entire far locks go below the scalp/head; crown and near-facing
        # locks are drawn over the cap. Order on actual projected depth.
        mid=path[len(path)//4:3*len(path)//4]
        depth=sum(view.depth(q) for q in mid)/len(mid)
        items.append((depth,k,points,radii,path))
    if swept and h.crown_root_fill>0. and scalp is not None and margin is not None:
        items.extend(_frontal_supports(fig,view,scalp,margin,lateral,h.crown_root_fill))
    if swept and scalp is not None and margin is not None:
        items.extend(_coverage_waves(fig,view,scalp,margin,lateral,h.crown_lock_split,h.rear_lock_fill))
    if swept and h.scalp_lock_coverage>0. and scalp is not None and margin is not None:
        items.extend(_crown_underlocks(fig,view,scalp,margin,lateral,h.scalp_lock_coverage))
        items.extend(_nape_underlocks(fig,view,scalp,margin,lateral,h.scalp_lock_coverage))
    items.sort(key=lambda i:i[0])
    if h.lock_volume>0. and scalp is not None and margin is not None:
        from .hairvolume import paint_volumes
        paint_volumes(ctx,pt,far,items,scalp,margin,color,swept)
        return
    # Ink the combined silhouette before the color pass. Overlapping locks
    # cover one another's ink; only the silhouette retains the full edge.
    for depth,k,points,radii,path in items:
        dest=far if far is not None and depth<-.045*hh else pt
        dest.region([_ribbon(points,radii)],shade(color,.25),outline=(.24-.07*h.lock_feather) if swept else .08,smooth=True)
    for depth,k,points,radii,path in items:
        dest=far if far is not None and depth<-.045*hh else pt
        base,gray,silver=lock_pigment(h,k,color,swept,definition)
        poly=_ribbon(points,radii)
        dest.flat([poly],shade(base,.13 if swept else .09),smooth=True)
        # Taper the cel planes at BOTH ends. This avoids squared-off
        # highlights on the swept hair, and visible strip ends on short cuts.
        band=_ribbon(points,radii,0,len(points),shift=-.10,width=.88)
        dest.flat([band],base,smooth=True)
        # Pigment follows the same projected strand, tapering into the root
        # and retaining dark margins. It is not an independent white mass.
        if silver:
            pig=mix(base,h.streak_color,.90)
            pigment=_ribbon(points,radii,1,len(points)-1,shift=-.08,width=h.streak_width,taper=True)
            dest.flat([pigment],pig,smooth=True)
            crest=_ribbon(points,radii,3,len(points)-3,shift=-.18,width=.22*h.streak_width,taper=True)
            dest.flat([crest],light(pig,.22),smooth=True)
        else:
            crest=_ribbon(points,radii,2,len(points)-2,shift=-.29,width=.31+.09*h.lock_feather,taper=True)
            dest.flat([crest],light(base,.17+.10*h.lock_feather),smooth=True)
            if h.gray_amount:
                # Narrow, tapered cel accents rather than one white ribbon.
                tint=mix(base,mix('#a39a96','#c5beba',h.gray_lightness),(.13+.42*gray)*(1.-h.gray_contrast)+h.gray_contrast*(.035+.48*gray))
                accents=((-.48,.085),(.06,.10),(.37,.065)) if h.lock_feather<.45 else ((.10,.14),)
                for offset,width in accents:
                    ribbon=_ribbon(points,radii,2,len(points)-2,shift=offset,width=width,taper=True)
                    dest.flat([ribbon],tint,smooth=True)
        if swept and definition>.5:
            groove=_ribbon(points,radii,2,len(points)-2,shift=.55,width=.075,taper=True)
            dest.flat([groove],shade(base,.22),smooth=True)
