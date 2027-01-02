"""Scalp-fitted hair masses for the smooth human construction.

The cut is a coverage boundary on an authored volumetric surface. A second
set of coverage fields describes the locks and tonal planes on that same
surface; it cannot float outside the haircut. All five views sample the
same geometry, including the handedness of a swept part. Keep the existing
hair/hair_back tracks, so wardrobe swaps and SVG overlays still work.
"""
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable

from .body import Figure
from .drawkit import Ctx
from .family import face_construction
from .geometry import Loft, RingKey, gauss, interp_knots, lerp, loft_region, polygon_area, smoothstep, wrap180
from .svgout import Paint, light, mix, shade, simplify

# Crown-to-chin fractions. The front is 0 degrees, back is 180.
# Each cut has its own fringe, temple, sideburn and nape. Short hair is
# cut around the ear instead of following a continuous helmet-like rim.
CUTS = {
    'buzz': ((0,.22),(30,.23),(52,.28),(67,.42),(76,.47),(85,.39),(104,.41),(120,.63),(180,.75)),
    'short': ((0,.20),(22,.20),(43,.22),(58,.28),(72,.46),(84,.39),(96,.36),(112,.46),(145,.68),(180,.73)),
    'side_part': ((0,.24),(24,.22),(45,.25),(60,.29),(74,.46),(86,.38),(98,.36),(112,.45),(145,.69),(180,.76)),
    'pixie': ((0,.26),(24,.25),(44,.25),(59,.27),(73,.43),(86,.34),(100,.33),(114,.41),(146,.61),(180,.67)),
    'center_part': ((0,.13),(14,.22),(32,.29),(51,.33),(66,.37),(76,.48),(88,.39),(100,.37),(116,.50),(145,.69),(180,.76)),
    'curly': ((0,.245),(25,.25),(44,.285),(59,.34),(73,.42),(88,.37),(105,.45),(125,.66),(180,.77)),
    'afro': ((0,.23),(30,.24),(48,.27),(64,.31),(82,.36),(112,.46),(140,.59),(180,.68)),
    'bob': ((0,.30),(22,.31),(42,.34),(54,.51),(65,.88),(82,.94),(110,.92),(140,.88),(180,.86)),
    'long': ((0,.15),(18,.20),(35,.29),(49,.39),(60,.90),(76,1.23),(100,1.14),(126,1.02),(180,.96)),
    'ponytail': ((0,.20),(24,.21),(44,.25),(62,.35),(73,.46),(86,.39),(106,.42),(126,.65),(180,.74)),
    'bun': ((0,.19),(24,.20),(44,.24),(62,.34),(73,.45),(86,.39),(106,.42),(126,.64),(180,.72)),
    'braid': ((0,.20),(24,.21),(44,.25),(62,.35),(73,.46),(86,.39),(106,.42),(126,.65),(180,.74)),
    # Swept crown, shaved temples, slicked-back sides, and a blunt fringe.
    'pompadour': ((0,.205),(25,.195),(47,.20),(60,.30),(76,.43),(92,.35),(110,.39),(146,.63),(180,.71)),
    'undercut': ((0,.21),(25,.21),(44,.20),(58,.16),(78,.14),(100,.19),(130,.30),(180,.39)),
    'slicked_back': ((0,.175),(24,.14),(46,.19),(62,.32),(73,.46),(88,.36),(106,.40),(143,.67),(180,.75)),
    'bangs': ((0,.39),(20,.39),(42,.40),(54,.48),(65,.86),(83,.92),(112,.88),(140,.85),(180,.86)),
    'twin_braids': ((0,.15),(20,.20),(42,.26),(62,.36),(77,.49),(91,.43),(113,.53),(144,.70),(180,.75)),
    'swept_waves': ((0,.115),(23,.12),(43,.15),(60,.23),(73,.40),(88,.32),(104,.45),(126,.75),(180,.85)),
    'balding': ((0,.14),(45,.17),(66,.38),(80,.47),(90,.41),(110,.47),(130,.67),(180,.77)),
}

# These styles really have a handed part. Do not mirror an ordinary right
# row to create a left row with the part on the wrong side.
ASYMMETRIC = frozenset(('side_part', 'pixie', 'undercut', 'swept_waves'))
GATHERED = frozenset(('ponytail', 'bun', 'braid'))
SCULPTED = frozenset(('short', 'side_part', 'pixie', 'center_part',
                       'pompadour', 'undercut', 'slicked_back', 'swept_waves'))
CURTAINS = frozenset(('bob', 'long', 'bangs'))
CURLY = frozenset(('curly', 'afro'))
# New authored human styles use the familiar legacy construction on other
# families, rather than changing their established head renderer.
LEGACY_CUT = {'pompadour':'short', 'undercut':'buzz', 'slicked_back':'center_part',
              'bangs':'bob', 'twin_braids':'braid', 'swept_waves':'side_part'}


def supported(fig: Figure, cut: str) -> bool:
    return (fig.species == 'human' and face_construction(fig.spec) == 'smooth'
            and cut in CUTS)


def hairline(fig: Figure, cut: str, alpha: float) -> float:
    """The edge of the cut; keep the pre-existing age recession convention.

    The fringe contains broad locks with tapering roots, not a sine wave
    along the entire forehead. Sideburns remain independent of fringe.
    """
    a = wrap180(alpha)
    aa = abs(a)
    f = interp_knots(aa, CUTS[cut])
    if cut == 'short':
        # A central forelock, smaller shoulders of hair and clean temples.
        # This cut is deliberately symmetric: no extra left-facing row.
        f += (.105*gauss(a, 0, 12) + .036*gauss(aa, 29, 10)
              - .029*gauss(aa, 18, 5) - .035*gauss(aa, 48, 7))
    elif cut == 'side_part':
        # A long sweep toward the left brow and a real notch at the part.
        f += (.102*gauss(a, -25, 26) + .038*gauss(a,-48,10)
              - .108*gauss(a, 33, 10) - .025*gauss(a,-10,5))
    elif cut == 'pixie':
        # Unequal short locks terminate at separate points along the fringe.
        f += (.106*gauss(a,-38,11)+.085*gauss(a,-10,8)
              +.041*gauss(a,16,10)-.049*gauss(a,-24,5)
              -.042*gauss(a,3,5)-.059*gauss(a,36,8))
    elif cut == 'center_part':
        f += .048*gauss(aa,38,15)-.045*gauss(a,0,8)
    elif cut == 'swept_waves':
        f += .065*gauss(a,-38,11) + .036*gauss(a,10,9) - .050*gauss(a,32,8)
        f += .055*gauss(aa,115,12) - .032*gauss(aa,98,8)
        f += .060*gauss(aa,145,10)-.036*gauss(aa,130,7)
        f -= .022*gauss(a,-38,16)
        # Fill the short side of the part without flattening its asymmetry.
        f += fig.spec.hair.part_fill*(.060*gauss(a,28,28)+.042*gauss(aa,48,22))
        f += .070*fig.spec.hair.nape_fill*gauss(aa,180,32)
        # A continuous, shallow underlayer supports lifted waves. Fill the
        # part and temples, not the entire forehead or the orbital region.
        f += fig.spec.hair.crown_root_fill*(.033*gauss(a,8,27)
                 +.051*gauss(a,37,23)+.030*gauss(a,-40,20))
        # Keep the high forehead, but connect the temple behind the part
        # and extend the covered rear rim into the nape.
        f += fig.spec.hair.crown_lock_split*(.035*gauss(a,29,15)+.025*gauss(a,-22,16))
        f += fig.spec.hair.rear_lock_fill*(.085*gauss(aa,143,35)+.080*gauss(aa,180,28))
    elif cut == 'pompadour':
        f += .025*gauss(a,0.,18.)-.014*gauss(aa,48.,10.)
    elif cut == 'undercut':
        f += .095*gauss(a,-24.,22.)-.043*gauss(a,33.,12.)+.028*gauss(a,-50.,13.)
    elif cut == 'slicked_back':
        f += .060*gauss(a,0.,10.)-.024*gauss(aa,29.,13.)
    elif cut == 'bangs':
        # Three broad locks in the fringe, not a straight helmet rim.
        f += .013*gauss(a,0.,10.)-.030*gauss(aa,13.,3.4)-.022*gauss(aa,34.,4.5)
    elif cut == 'twin_braids':
        f += .025*gauss(aa,28.,15.)-.035*gauss(a,0.,8.)
    elif cut in CURLY:
        # A set of unequal rounded locks at the forehead and temples.
        f += sum(d*gauss(aa,c,w) for c,w,d in _curl_fringe(fig.spec.seed,cut))
    elif cut in CURTAINS:
        if cut == 'bob':
            f += .045*gauss(aa, 26, 16) - .035*gauss(a, 0, 8)
        else:
            # Rounded forelocks sweep away from the center part.
            f += .038*gauss(aa, 32., 12.)-.018*gauss(a,0.,9.)
        # Ends of the side curtains fall to different heights.
        f -= smoothstep(58.,76.,aa)*(.045+.035*math.cos(math.radians(aa*8+22.)))
    if fig.spec.body.age > .6 and cut not in ('bob','long','pixie','bangs'):
        f -= .08 * fig.spec.hair.age_recession * (fig.spec.body.age-.6)/.4 * max(0.,1.-aa/70.)
    if cut in SCULPTED:
        f -= fig.spec.hair.hairline_recession * (1.-smoothstep(20., 66., aa))
    # Lift the forehead-facing edge, while retaining temple and sideburn coverage.
    f -= .07 * fig.spec.hair.fringe_lift * (1.-smoothstep(24.,65.,aa))
    # Do not turn the fringe into an opaque patch over very high eyes.
    # The temple and sideburns are outside the orbital region.
    if aa < 60:
        limit = fig.face['eye_f'] - .085 + .30*smoothstep(42,60,aa)
        f = min(f, limit)
    return f


def coverage(fig: Figure, cut: str, lateral: float) -> Callable[[float,float],float]:
    # Cache the angular hairline: every ring samples the same angles.
    cache = {}
    def edge(alpha, y):
        a = wrap180(alpha*lateral)
        if a not in cache:
            cache[a] = hairline(fig, cut, a)
        f = (y-fig.crown)/fig.hh
        v = cache[a]-f
        if cut == 'balding':
            v = min(v,(abs(a)-66.)*.004,
                    f-interp_knots(abs(a),((66,.40),(100,.28),(180,.23))))
        return v
    return edge


@lru_cache(maxsize=256)
def _curl_fringe(seed: int, cut: str):
    rng = random.Random(f'{seed}:{cut}:fringe')
    count = 4 if cut == 'curly' else 7
    step = 78./count
    return tuple((i*step+rng.uniform(-.18,.18)*step,
                  rng.uniform(.30,.48)*step,
                  rng.uniform(.018,.047)*(1. if cut=='curly' else .76))
                 for i in range(count+1))


@dataclass(frozen=True)
class CurlClump:
    angle: float
    height: float
    width: float
    radius: float
    lift: float
    lean: float


@lru_cache(maxsize=128)
def curl_sites(seed: int, cut: str, top: float) -> tuple[CurlClump,...]:
    """Unequal overlapping lobes, reflected across the median plane."""
    rng = random.Random(f'{seed}:{cut}:clusters')
    coarse = cut == 'curly'
    rows = 7 if coarse else 10
    spacing = (.85-top)/rows
    clumps = []
    # Jittered, staggered sites at nearly equal physical spacing. A narrow
    # arc at the crown represents the same distance as a wider arc lower
    # down. Heights vary *within* each group, not just from row to row.
    for row in range(rows+1):
        f = top+(row+.34)*spacing
        radial = smoothstep(top,top+.28,f)
        n = max(3,round((8 if coarse else 13)*(.48+.52*radial)))
        step = 180./n
        offset=(.48 if row%2 else .04)*step
        for i in range(-1,n+1):
            a = i*step+offset+rng.uniform(-.30,.30)*step
            # Reflect across the median plane; avoid repeated boundary sites.
            if a<0. or a>180.: continue
            clumps.append(CurlClump(a,f+spacing*rng.uniform(-.50,.50),
                step*rng.uniform(.68,1.04),spacing*rng.uniform(.78,1.08),
                rng.uniform(.70,1.20),rng.uniform(-.40,.40)))
        # A centered clump closes the seam where the two halves meet.
        for a in (0.,180.):
            if row%2==0:
                clumps.append(CurlClump(a,f+spacing*rng.uniform(-.35,.35),
                    step*.69,spacing*.92,rng.uniform(.80,1.1),0.))

    return tuple(clumps)


def curl_field(fig: Figure, cut: str, top: float):
    """Shared dominant-clump envelope rather than a sum of ripple waves."""
    clumps = curl_sites(fig.spec.seed,cut,top)

    @lru_cache(maxsize=256)
    def active(f):
        return tuple(c for c in clumps if abs(f-c.height)<c.radius)

    @lru_cache(maxsize=32768)
    def sample(a,f):
        a=abs(wrap180(a))
        best=0.; second=0.; ux=uy=0.
        for c in active(f):
            v=(f-c.height)/c.radius
            u=(a-c.angle)/c.width-c.lean*v
            r2=u*u+v*v
            if r2>=1.: continue
            h=c.lift*(1.-r2)**1.10
            if h>best:
                best,second=h,best
                ux,uy=u,v
            elif h>second:
                second=h
        return best,ux,uy,best-second
    return sample


@dataclass(frozen=True)
class ScalpLock:
    """A curved lock on the scalp, measured in crown fractions and angles.

    The centerline is a quadratic curve in (angle, height) coordinates.
    The same tapered cross-section determines both physical relief and ink.
    """
    root: float
    tip: float
    angles: tuple[float,float,float]
    width: float
    lift: float = 1.

    def sample(self, a: float, f: float) -> tuple[float,float,float]:
        u = (f-self.root)/(self.tip-self.root)
        if not 0. < u < 1.:
            return 0., 0., 0.
        v = 1.-u
        a0,a1,a2 = self.angles
        center = a0*v*v + 2.*a1*u*v + a2*u*u
        envelope = math.sin(math.pi*u)**.65
        width = self.width*(.23+.77*envelope)
        x = wrap180(a-center)/width
        # Rounded ridge with a pointed root and tip. The signed
        # cross-section also locates the lit and shaded flanks.
        h = self.lift*envelope*max(0.,1.-x*x)**1.65
        return h, x, u


def scalp_locks(cut: str) -> tuple[ScalpLock,...]:
    """Coherent growth directions for each short hairstyle.

    These are broad locks, not individual strands. Mirror pairs are
    explicit for cuts that share the engine's mirrored facing rows.
    """
    L = ScalpLock
    def pair(root,tip,angles,width,lift=1.):
        return (L(root,tip,angles,width,lift),
                L(root,tip,tuple(-a for a in angles),width,lift))
    rear = (L(-.015,.74,(180.,180.,180.),29.,.56),
            *pair(-.025,.68,(126.,150.,151.),26.,.52),
            *pair(-.03,.48,(88.,108.,116.),24.,.42))
    if cut == 'short':
        return (L(-.075,.345,(0.,0.,0.),22.,1.13),
                *pair(-.05,.31,(18.,24.,28.),19.,.90),
                *pair(-.035,.43,(37.,54.,71.),23.,.61),*rear)
    if cut == 'side_part':
        # A fan of overlapping swept locks originates at the high part.
        return (L(-.065,.345,(30.,-7.,-55.),30.,1.08),
                L(-.045,.345,(42.,12.,-26.),23.,1.02),
                L(-.025,.30,(49.,36.,-3.),20.,.82),
                L(-.015,.46,(61.,64.,79.),26.,.66),
                L(-.035,.51,(-57.,-89.,-105.),29.,.68),*rear)
    if cut == 'pixie':
        return (L(-.095,.355,(-6.,-16.,-39.),24.,1.18),
                L(-.070,.345,(22.,-2.,-10.),20.,1.06),
                L(-.045,.31,(49.,32.,17.),17.,.84),
                L(-.060,.47,(-58.,-52.,-76.),24.,.78),
                L(-.035,.43,(85.,83.,72.),19.,.56),*rear)
    if cut == 'swept_waves':
        # A buoyant asymmetrical wave, broad swept clumps and a long nape.
        return (L(-.25,.26,(47.,8.,-49.),26.,1.30),
                L(-.23,.27,(65.,46.,8.),22.,1.20),
                L(-.17,.43,(-6.,-63.,-103.),24.,1.20),
                L(-.12,.48,(76.,83.,103.),25.,.95),
                L(-.075,.80,(-100.,-135.,-169.),33.,1.06),
                L(-.11,.75,(111.,137.,165.),30.,.95),
                L(-.085,.83,(180.,170.,180.),34.,.86),
                *pair(-.015,.76,(103.,126.,142.),24.,.76))
    if cut == 'pompadour':
        # The front rolls upward/back in a tall, continuous quiff.
        return (L(-.25,.27,(0.,0.,0.),27.,1.20),
                *pair(-.23,.30,(14.,24.,40.),25.,1.04),
                *pair(-.19,.46,(40.,61.,83.),29.,.65),
                *pair(-.13,.59,(86.,115.,140.),27.,.46),*rear)
    if cut == 'undercut':
        return (L(-.16,.29,(31.,4.,-46.),30.,1.16),
                L(-.13,.25,(42.,21.,-14.),24.,1.02),
                L(-.10,.24,(58.,53.,29.),23.,.81),
                L(-.10,.28,(-44.,-63.,-80.),24.,.72),
                *pair(-.07,.36,(88.,112.,128.),27.,.62),
                L(-.04,.42,(180.,180.,180.),38.,.6))
    if cut == 'slicked_back':
        return (L(-.06,.23,(0.,0.,0.),13.,.80),
                *pair(-.045,.34,(13.,38.,58.),19.,.74),
                *pair(-.025,.46,(36.,70.,100.),22.,.69),
                *pair(-.012,.65,(70.,118.,151.),24.,.60),*rear)
    if cut == 'center_part':
        return (*pair(-.045,.37,(5.,29.,47.),25.,1.13),
                *pair(-.015,.47,(28.,51.,75.),25.,.80),
                *pair(-.025,.56,(64.,92.,112.),23.,.63),*rear)
    return ()


def scalp_part(cut: str, f: float) -> tuple[float,float] | None:
    """Center and half-width of a root crease, in scalp angles.

    Width fades into the crown and forehead. A crease is not a detached
    gap in the hair mask; the narrow root plane is painted on its surface.
    """
    if cut not in ('side_part','center_part'):
        return None
    stop = .23 if cut=='side_part' else .125
    u = (f+.025)/(stop+.025)
    if not 0. < u < 1.:
        return None
    center = 27.+8.*u if cut=='side_part' else 0.
    return center, (2.8 if cut=='side_part' else 3.6)*math.sin(math.pi*u)**.45


def scalp_field(cut: str, rear_fill: float = 0.):
    """Shared lock envelope. The highest overlapping lock owns the surface.

    Caching is local to a single haircut: the same ring samples are used
    repeatedly for silhouette, shadow, crest and part. No global state.
    """
    locks = scalp_locks(cut)
    if cut=='swept_waves' and rear_fill>0.:
        # Short interlocking ridges cover the posterior shell itself. They
        # remain visible wherever the free swept volumes separate. Avoid a
        # single broad median leaf extending all the way to the nape.
        L=ScalpLock
        locks=locks[:4]+tuple(L(k.root,k.tip,k.angles,k.width,k.lift*(1.-.67*rear_fill)) for k in locks[4:])
        locks+=tuple(L(root,tip,angles,w,lift*rear_fill) for root,tip,angles,w,lift in (
            (-.135,.245,(101.,127.,155.),27.,1.14),
            (-.13,.285,(159.,186.,210.),28.,1.22),
            (-.12,.31,(220.,243.,269.),25.,1.08),
            (.115,.49,(109.,135.,160.),26.,1.15),
            (.14,.53,(156.,181.,205.),27.,1.18),
            (.155,.56,(213.,240.,262.),27.,1.12),
            (.365,.79,(125.,146.,172.),29.,1.10),
            (.375,.84,(177.,199.,222.),28.,1.12),
            (.49,.93,(161.,180.,191.),23.,1.10),
            (.46,.82,(225.,245.,261.),25.,1.06),
        ))
    if not locks:
        raise ValueError(f"No sculpted locks for {cut!r}")

    @lru_cache(maxsize=24576)
    def sample(a: float, f: float) -> tuple[float,float,float,float]:
        ranked = sorted((lock.sample(a,f) for lock in locks),
                        key=lambda q:q[0],reverse=True)
        h,x,u=ranked[0]
        return h,x,u,h-ranked[1][0]
    return sample


def curtain_lock(a: float, f: float, cut: str) -> tuple[float,float]:
    """Broad flowing lock relief and its signed cross-section.

    The symmetric profile follows the descending curtain instead of a
    vertical grid. Both the silhouette and paint sample this field.
    """
    a=abs(wrap180(a))
    u=smoothstep(.07,1.15,f)
    phase=(a-10.*math.sin(math.pi*u)-7.*u)/32.
    x=2.*(phase-math.floor(phase+.5))
    envelope=smoothstep(-.02,.19,f)*(1.-.40*smoothstep(.85,1.26,f))
    if cut in ('bob','bangs'): envelope*=1.-.22*smoothstep(.73,.98,f)
    return envelope*max(0.,1.-x*x)**1.55,x


class HairLoft(Loft):
    """Cache the rings for several color planes on a single, immutable cut."""
    def __post_init__(self):
        super().__post_init__()
        self._rings = {}

    def ring(self, y, n=72):
        key = y,n
        if key not in self._rings:
            self._rings[key] = super().ring(y,n)
        return self._rings[key]


class ScalpLoft(HairLoft):
    """A few more samples resolve fine parting grooves and tapered tips."""
    def ring(self, y, n=72):
        return super().ring(y,max(n,120))


def surface(fig: Figure, cut: str, thickness: float, lateral: float, *, field=None) -> HairLoft:
    """Reshape the skull into the volume of the haircut.

    Scale ring radii from the crown instead of adding a constant radius to
    tiny crown rings (which produced a bump and a shelf). Expand the mass
    differently at crown, temple and nape. All changes are in head space.
    """
    hh, sk = fig.hh, fig.skull
    t = thickness
    # Lift vs. lateral bulk. Volume remains the existing authoring knob.
    lift, bulk = {
        'buzz':(.50,.45),'short':(1.10,.42),'side_part':(1.06,.49),
        'pixie':(.86,.34),'center_part':(.85,.43),'curly':(1.,.84),
        'afro':(1.,.74),'bob':(.75,.86),'long':(.75,.83),
        'ponytail':(.64,.64),'bun':(.64,.64),'braid':(.64,.64),
        'balding':(.32,.68), 'pompadour':(1.60,.39), 'undercut':(1.21,.32),
        'slicked_back':(.70,.32), 'swept_waves':(.55,.22), 'bangs':(.73,.86), 'twin_braids':(.64,.64),
    }[cut]
    if cut == "swept_waves":
        # A fuller part supports the swept locks with a connected crown.
        lift += .26*fig.spec.hair.part_fill + .18*fig.spec.hair.crown_root_fill
        bulk += .11*fig.spec.hair.part_fill
    keys = []
    mx = max(k.rx for k in sk.keys)
    mz = max(k.rzb for k in sk.keys)
    for k in sk.keys:
        f = (k.y-fig.crown)/hh
        taper = 1.-smoothstep(.35,.78,f)
        y = k.y - lift*t*(1.-smoothstep(0.,.66,f))
        scale = 1.+bulk*t/max(.001,mx)*(.34+.66*taper)
        rx, front, rear = k.rx*scale,k.rzf*scale,k.rzb*scale
        cl, cz = k.cl, k.cz
        if cut in ASYMMETRIC:
            # The crown mass leans into the swept lock. Keep its roots
            # centered at the temple and nape, and mirror the actual mass.
            crown = 1.-smoothstep(.06,.49,f)
            cl -= lateral*t*{'side_part':.27,'pixie':.38,'undercut':.30,'swept_waves':.27}[cut]*crown
            cz += {'side_part':.16,'pixie':.08,'undercut':.10,'swept_waves':.12}[cut]*t*crown
            if cut=='pixie':
                rear *= 1.-.035*smoothstep(.10,.36,f)
        if cut in CURTAINS:
            # Keep a hanging curtain rather than pinching the haircut into
            # the jaw. The front half of the face is cut away by coverage.
            hang = smoothstep(.46,.78,f)
            rx = lerp(rx,mx+t*.70,hang)
            rear = lerp(rear,mz*.87+t*.60,hang)
            # Hair hangs beside and behind the neck; don't inherit the
            # chin's very anterior center as its lower rings narrow.
            cz = lerp(cz,-.10*hh,hang)
            front = lerp(front,.14*hh,hang)
            if cut in ('bob','bangs'):
                rx -= .045*hh*smoothstep(.80,1.,f)
        if cut in SCULPTED:
            crown = 1.-smoothstep(.03,.34,f)
            lower = smoothstep(.34,.92,f)
            temple = smoothstep(.16,.40,f) * (1.-smoothstep(.52,.86,f))
            # Lift the frontal crown without inflating the nape. The quiff
            # and pixie also lean forward, independently of the head's shape.
            rx *= 1. + .025*crown
            cz += t*crown*{'short':.48,'side_part':.25,'pixie':.38,'center_part':.02,
                           'pompadour':.48,'undercut':.28,'slicked_back':.05,'swept_waves':.23}[cut]
            # The swept and center-part cuts have a broad crown, while
            # pixie keeps the sides and rear tight with raised front locks.
            if cut == 'pixie':
                rear = lerp(rear,k.rzb,.65*smoothstep(.08,.35,f))
            if cut == 'center_part':
                rx += .13*t*gauss(f,.14,.10)*smoothstep(0.,.06,f)
            # Keep the crown buoyant, but fit the lower shell closer to the
            # skull so the short cuts stop reading like rigid caps.
            rx = lerp(rx, k.rx, (.62 if cut=='short' else .46 if cut=='center_part' else .36)*temple)
            rear = lerp(rear, k.rzb, (.74 if cut=='short' else .62 if cut=='center_part' else .45)*lower)
            front = lerp(front, k.rzf, (.50 if cut!='pixie' else .30)*smoothstep(.22,.58,f))
            if cut == 'swept_waves':
                # Keep the wave behind the temples full rather than tightly clipped.
                pole = smoothstep(0., .06, f)
                rx += .08*t*gauss(f,.53,.23)*pole
                rear += .11*t*gauss(f,.48,.25)*pole
                rear += .14*t*fig.spec.hair.nape_fill*gauss(f,.72,.18)*pole
                # Support the counter-sweep with a continuous underlying mass.
                rx += .18*t*fig.spec.hair.part_fill*gauss(f,.18,.13)*smoothstep(0.,.06,f)
                front += .24*t*fig.spec.hair.part_fill*gauss(f,.14,.12)*smoothstep(0.,.06,f)
                # Carry a little more of the crown below the free arches.
                # This is limited to the top, not a larger helmet or nape.
                crest=gauss(f,.095,.115)*smoothstep(0.,.035,f)
                rx += .20*t*fig.spec.hair.crown_root_fill*crest
                front += .18*t*fig.spec.hair.crown_root_fill*crest
                rear += .13*t*fig.spec.hair.crown_root_fill*crest
            if cut == 'pompadour':
                # A raised frontal crest with a tight nape. The upper
                # sections sweep forward before returning to the forehead.
                rise=smoothstep(0.,.08,f)*(1.-smoothstep(.16,.44,f))
                front += .39*t*rise
                rear = lerp(rear,k.rzb,.80*smoothstep(.08,.40,f))
            elif cut in ('undercut','slicked_back'):
                if cut=='undercut':
                    rx=lerp(rx,k.rx,.72*smoothstep(.10,.34,f))
                rear = lerp(rear,k.rzb,.60*smoothstep(.16,.50,f))
                rx = lerp(rx,k.rx,.48*smoothstep(.16,.48,f))
        keys.append(RingKey(y,rx,front,rear,cl,cz,k.sq))
    if cut=='afro':
        # Hair volume here has its own rounded envelope, not a scaled skull.
        # This is a near-spherical mass tapering into a smaller nape; the
        # cut boundary below it still leaves the face uncovered.
        top, middle, bottom = -t/hh, .20, .88
        rx = mx+.66*t
        front = max(k.rzf for k in sk.keys)+.51*t
        rear = mz+.60*t
        center = sk.section(fig.fy(.30)).cz
        keys=[]
        for i in range(33):
            f=lerp(top,bottom,i/32.)
            span=middle-top if f<middle else bottom-middle
            radius=math.sqrt(max(0.,1.-((f-middle)/span)**2))
            keys.append(RingKey(fig.fy(f),rx*radius,front*radius,rear*radius,0.,center,2.))
    if cut=='long':
        last=keys[-1]
        # Two overlapping lengths of the same hair. The front locks taper
        # at the collar; the back mass continues down between the shoulders.
        keys.append(RingKey(fig.fy(1.24),last.rx*.86,last.rzf*.8,last.rzb*.93,last.cl,last.cz-.045*hh,last.sq))


    if cut in SCULPTED and field is None:
        field = scalp_field(cut,fig.spec.hair.rear_lock_fill)
    if cut in CURLY and field is None:
        field = curl_field(fig,cut,(keys[0].y-fig.crown)/hh)
    edge_cache = {}
    def clumps(alpha,y):
        a=wrap180(alpha*lateral)
        f=(y-fig.crown)/hh
        pole=smoothstep((keys[0].y-fig.crown)/hh,
                        (keys[0].y-fig.crown)/hh+.16,f)
        if a not in edge_cache:
            edge_cache[a] = hairline(fig,cut,a)
        edge=edge_cache[a]-f
        # Near a fitted hairline return toward the scalp. The strand tips
        # still have thickness, but do not form a hard ledge over the ears.
        gate=smoothstep(-.04,.15,edge)
        if cut in CURLY:
            h,_,_,_=field(a,f)
            # Rounded clumps own both the contour and their colored flanks.
            # Do not cut a negative groove into the skin at the hairline.
            return t*pole*(.46 if cut=='curly' else .25)*h*(.72+.28*gate)
        if cut in CURTAINS:
            height,_=curtain_lock(a,f,cut)
            return (.40*t+.010*hh)*pole*height*(.40+.60*gate)
        if cut in SCULPTED:
            height, _, _, _ = field(a,f)
            part=scalp_part(cut,f)
            if part is not None:
                center,width=part
                # Depress the ridge at the roots of the two combed masses.
                # Never subtract from the fitted skull shell itself.
                height *= .14+.86*smoothstep(0.,width*2.4,abs(wrap180(a-center)))
            # A positive raised lock cannot dig into the bare skull. Fade
            # into the rim and the closed crown; the locks remain rooted.
            relief=(.24 if cut=='swept_waves' else .72)*t*pole*height*(.40+.60*gate)
            if cut=='swept_waves':
                # Raised individual locks, including the waves behind the ear.
                wave=sum(gauss(abs(a),az,13.)*gauss(f,level,.12) for az,level in
                         ((36.,.05),(69.,.24),(102.,.42),(128.,.54),(160.,.43)))
                relief+=.18*t*pole*wave*(.35+.65*gate)
                # Stronger short-wave relief over the exposed posterior
                # scalp, with no inflation of the forehead or cheeks.
                relief+=.42*t*pole*height*fig.spec.hair.rear_lock_fill*smoothstep(70.,111.,abs(a))*(.40+.60*gate)
            if cut=='undercut':
                relief*=.18+.82*smoothstep(-.005,.10,edge)
            return relief

        return 0.
    bumps=[clumps] if cut in SCULPTED | CURLY | CURTAINS else []
    cls = ScalpLoft if cut in SCULPTED | CURLY | CURTAINS else HairLoft
    return cls(keys, bumps, shape_preserving=True)


def _polys(ctx, loft, margin):
    # Ring coverage changes topology at the fringe. Ignore degenerate
    # subpixel islands there; otherwise an outline can magnify one into a
    # stray dot. Keep the actual cut and every substantial lock.
    return [simplify(p,tol=.025) for p in loft_region(ctx.view,loft,loft.top,loft.bottom,
                                                     margin,step=ctx.fig.hh/110)
            if polygon_area(p) > .00012*ctx.fig.hh**2]



def paint(ctx: Ctx, pt: Paint, cut: str, thickness: float, color: str, *, far: Paint | None = None) -> None:
    """Two broad tonal planes and a few shaped lock masses on the cut.

    All tonal regions are intersected with the same surface coverage. No
    projected strokes extend outside the fringe or silhouette. No gradient
    masks or view-specific sprite drawings are needed.
    """
    fig, view = ctx.fig, ctx.view
    if cut in SCULPTED and fig.spec.hair.gray_amount:
        color = mix(color, '#827b78', .12*fig.spec.hair.gray_amount*(1.-.85*fig.spec.hair.gray_contrast))
    lateral = view.lateral if cut in ASYMMETRIC else 1.
    field = scalp_field(cut,fig.spec.hair.rear_lock_fill) if cut in SCULPTED else None
    curls = curl_field(fig,cut,-thickness/fig.hh) if cut in CURLY else None
    lf = surface(fig,cut,thickness*fig.spec.hair.scalp_bulk if cut in SCULPTED else thickness,lateral,field=field or curls)
    base = coverage(fig,cut,lateral)
    m = base
    if far is not None and cut in CURTAINS and view.c > .15 and abs(view.s) > .15:
        # The opposite curtain runs behind the cheek and jaw. It cannot
        # be painted on top of the face just because it lies on a visible
        # arc of the *hair* loft. Split the same mass into depth layers,
        # with a small overlap under the main crown to avoid a seam.
        sign = math.copysign(1.,view.s)
        def far_margin(a,y):
            f=(y-fig.crown)/fig.hh
            return min(f-.42,sign*math.sin(math.radians(a))-.20)
        def m(a,y):
            return min(base(a,y),.018-far_margin(a,y))
        def rear(a,y):
            return min(base(a,y),far_margin(a,y)+.018)
        far.region(_polys(ctx,lf,rear),shade(color,.13),outline=.39)
    if cut == 'undercut':
        # Close-cropped sides run below the shaped long top. Use a fitted
        # skull shell, not the raised crown, for this separate material plane.
        shorn=fig.skull.shell(.010*fig.hh)
        cropped=coverage(fig,'buzz',1.)
        stubble=mix(color,ctx.skin,.26)
        pt.region(_polys(ctx,shorn,cropped),stubble,outline=.24,smooth=True)
        def fade(a,y):
            f=(y-fig.crown)/fig.hh
            return min(cropped(a,y),hairline(fig,cut,a*lateral)+.13-f)
        pt.flat(_polys(ctx,shorn,fade),mix(color,ctx.skin,.10),smooth=True)
    pt.region(_polys(ctx,lf,m),color,outline=.39)

    def f_of(y): return (y-fig.crown)/fig.hh
    def plane(a,y):
        f=f_of(y)
        # Curved shadow over the rear/underside, following the hair mass.
        return min(m(a,y),(-34.-23.*gauss(f,.14,.25)-wrap180(a+view.yaw))/95.
                   + .10*smoothstep(.48,.94,f))
    pt.flat(_polys(ctx,lf,plane),shade(color,.17 if cut in SCULPTED | CURLY else .24))
    if field is not None:
        paint_sculpted(ctx,pt,lf,m,cut,lateral,field,color)
        from .hairlocks import paint_locks
        paint_locks(ctx,pt,far,cut,color,scalp=lf,margin=m)
        return

    if cut in ('buzz','balding'):
        return
    # A lock is a curved, tapered angular strip. The tint fills a mass of
    # hair in the direction it grows, rather than drawing vertical stripes.
    def lock(start,stop,center,width,tint):
        def margin(a,y):
            f=f_of(y)
            u=(f-start)/(stop-start)
            if not 0.<u<1.:
                return -1.
            w=width*math.sin(math.pi*u)**.72
            delta=abs(wrap180(a*lateral-center(u)))
            return min(m(a,y)-.010,(w-delta)/90.)
        pt.flat(_polys(ctx,lf,margin),tint)

    shine=light(color,.085)
    glint=light(color,.16)
    shadow=shade(color,.145)
    if cut in CURLY:
        # The same irregular clumps used to deform the loft supply a small
        # number of coherent colored regions. The lit side of each lobe
        # rolls over a darker underside, with no independently stamped dot.
        curl=curls
        def params(a,y):
            h,x,v,gap=curl(wrap180(a),f_of(y))
            return h,x,v,gap
        def underside(a,y):
            h,x,v,gap=params(a,y)
            outer=1.-(x/.84)**2-((v-.08)/.92)**2
            inner=((x+.17)/.76)**2+((v+.24)/.76)**2-1.
            return min(m(a,y)-.008,h-.07,outer,inner,v+.40*x-.06,gap-.015)
        def crest(a,y):
            h,x,v,gap=params(a,y)
            outer=1.-((x+.04)/.76)**2-((v+.12)/.78)**2
            inner=((x-.15)/.67)**2+((v-.15)/.68)**2-1.
            # A curled crest, broad at the shoulder, tapered into the root.
            return min(m(a,y)-.010,h-.14,outer,inner,-v-.25*x+.11,gap-.025)
        pt.flat(_polys(ctx,lf,underside),shade(color,.105),smooth=True)
        pt.flat(_polys(ctx,lf,crest),light(color,.065 if cut=='curly' else .035),smooth=True)
        paint_curl_hooks(ctx,pt,lf,m,cut,curl,color)
        return
    if cut in CURTAINS:
        # Shade the flanks of the same raised locks that form the silhouette.
        def flank(a,y):
            f=f_of(y); h,x=curtain_lock(a*lateral,f,cut)
            w=.25*smoothstep(.10,.38,f)*(1.-.45*smoothstep(.78,1.23,f))
            return min(m(a,y)-.008,h-.12,w-abs(x-.65))
        def ridge(a,y):
            f=f_of(y); h,x=curtain_lock(a*lateral,f,cut)
            w=.37*smoothstep(.07,.33,f)*(1.-.65*smoothstep(.68,1.20,f))
            return min(m(a,y)-.012,h-.32,w-abs(x+.17))
        pt.flat(_polys(ctx,lf,flank),shade(color,.14),smooth=True)
        pt.flat(_polys(ctx,lf,ridge),light(color,.10),smooth=True)
    else:
        # Continuous combed paths from forehead, temple and nape toward
        # the actual gather. The near-side paths also describe the direction
        # of the hair in profile instead of painting independent leaf shapes.
        target = .24 if cut == 'bun' else .54 if cut=='twin_braids' else .37
        for start, height, width, tint in ((0., .06, .044, shine),
                                           (25., .18, .037, glint),
                                           (64., .30, .054, shadow),
                                           (115., .59, .043, shine)):
            def swept(a,y,start=start,height=height,width=width):
                aa=abs(wrap180(a))
                destination=124. if cut=='twin_braids' else 180.
                u=(aa-start)/(destination-start)
                if not 0.<u<1.: return -1.
                center=lerp(height,target,smoothstep(0.,1.,u)) - .065*math.sin(math.pi*u)
                w=width*math.sin(math.pi*u)**.65
                return min(m(a,y)-.008,w-abs(f_of(y)-center))
            pt.flat(_polys(ctx,lf,swept),tint)
        if cut in GATHERED and fig.spec.hair.streak_color:
            # Symmetric, swept locks; the same material follows the scalp
            # through every view and terminates at the actual gather.
            # Broad silver planes rather than a sprinkling of grey hairs.
            for start, height, width, tint in (
                (12., .180, .045, fig.spec.hair.streak_color),
                (35., .275, .026, shade(fig.spec.hair.streak_color,.18)),
            ):
                def streak(a,y,start=start,height=height,width=width):
                    u=(abs(wrap180(a))-start)/(180.-start)
                    if not 0.<u<1.: return -1.
                    center=lerp(height,target,smoothstep(0.,1.,u))-.052*math.sin(math.pi*u)
                    w=width*math.sin(math.pi*u)**.55
                    return min(m(a,y)-.005,w-abs(f_of(y)-center))
                pt.flat(_polys(ctx,lf,streak),tint,smooth=True)


def paint_curl_hooks(ctx: Ctx, pt: Paint, loft: HairLoft, margin, cut: str,
                     field, color: str) -> None:
    """Curving folds on the exposed lobes, with no detached texture stamps.

    Each hook follows a winding path in the lobe's own coordinates. Clip
    it by both the cut and the owning lobe so it cannot cross the fringe,
    overlap an adjacent curl or hang over the side of the head.
    """
    fig=ctx.fig
    top=(loft.top-fig.crown)/fig.hh
    coarse=cut=='curly'
    for c in curl_sites(fig.spec.seed,cut,top):
        if c.lift<(.78 if coarse else .93):
            continue
        for sign in ((1.,) if c.angle in (0.,180.) else (-1.,1.)):
            run=[]
            def flush():
                # Keep a meaningful sweep, not lots of tiny isolated marks.
                if len(run)>=7:
                    pt.line(run,light(color,.14 if coarse else .075),
                            fig.hh*(.018 if coarse else .011),fixed=True)
                run.clear()
            for i in range(25):
                u=i/24.
                # Open hooked curl, broad at the start and turning inward.
                theta=math.radians(-166.+252.*u)
                r=lerp(.62,.27,u)
                x=r*math.cos(theta)
                v=r*math.sin(theta)
                f=c.height+c.radius*v
                a=sign*(c.angle+c.width*(x+c.lean*v))
                y=fig.fy(f)
                h,_,_,_=field(a,f)
                own=c.lift*(1.-x*x-v*v)**1.10
                if (abs(a)<=180. and sign*a>=0. and loft.top+.015*fig.hh<y<loft.bottom
                        and margin(a,y)>.027 and ctx.view.facing(a)>.36
                        and h-own<.055):
                    run.append(ctx.view.project(loft.point(a,y)))
                else:
                    flush()
            flush()


def paint_sculpted(ctx: Ctx, pt: Paint, loft: HairLoft, margin, cut: str,
                   lateral: float, field, color: str) -> None:
    """Ink the flanks of the raised locks, using their own surface field.

    Rounded crests taper into adjacent locks. Highlight and separation
    bands cannot extend beyond the physical cut, and the dark part follows
    its root rather than appearing as an isolated mark on the forehead.
    """
    fig = ctx.fig
    def params(a,y):
        f=(y-fig.crown)/fig.hh
        h,x,u,ownership=field(wrap180(a*lateral),f)
        # On symmetric cuts light each half from its center outwards.
        if cut not in ASYMMETRIC:
            x *= -1. if wrap180(a*lateral)<0. else 1.
        return f,h,x,u,ownership

    def flank(a,y):
        _,h,x,u,ownership=params(a,y)
        # One shaded flank per lock, rather than outlining every lock on
        # both sides. At crossovers the underlying locks share a root tone.
        return min(margin(a,y)-.006,h-.09, .95-x,x-.48,
                   u-.08,.94-u,ownership-.025)
    pt.flat(_polys(ctx,loft,flank),shade(color,.20))

    def crest(a,y):
        _,h,x,u,ownership=params(a,y)
        # Smaller raised highlights than the old leaf-shaped painted strips.
        # Fall off near the nape and toward the existing shadow side.
        strength = .27+.15*max(0.,-wrap180(a+ctx.view.yaw)/90.)
        return min(margin(a,y)-.012,h-strength, x+.48,.18-x,
                   u-.11,.80-u,ownership-.035)
    pt.flat(_polys(ctx,loft,crest),light(color,.105))

    def shine(a,y):
        _,h,x,u,ownership=params(a,y)
        return min(margin(a,y)-.018,h-.62,x+.27,-.02-x,
                   u-.23,.56-u,ownership-.11)
    pt.flat(_polys(ctx,loft,shine),light(color,.155))

    if cut == 'swept_waves':
        def valley(a,y):
            _,h,x,u,ownership=params(a,y)
            return min(margin(a,y)-.012,h-.06,.24-ownership,.96-u,u-.04)
        pt.flat(_polys(ctx,loft,valley),shade(color,.33),smooth=True)
        def raised(a,y):
            _,h,x,u,ownership=params(a,y)
            return min(margin(a,y)-.010,h-.15,.33-abs(x+.31),u-.045,.94-u)
        pt.flat(_polys(ctx,loft,raised),light(color,.18),smooth=True)
    if cut == 'swept_waves' and fig.spec.hair.lock_definition<=0.:
        # A handful of swept grooves on the same scalp as the relief, with
        # no screen-space strands or independently drawn character views.
        for lock in scalp_locks(cut):
            run=[]
            def flush():
                if len(run)>4:
                    pt.line(run,shade(color,.31),fig.hh*.014,fixed=True)
                run.clear()
            for i in range(33):
                u=.07+.86*i/32.
                v=1.-u
                f=lerp(lock.root,lock.tip,u)
                a0,a1,a2=lock.angles
                a=wrap180(a0*v*v+2*a1*u*v+a2*u*u+lock.width*.64*math.sin(math.pi*u))*lateral
                y=fig.fy(f)
                if (loft.top<y<loft.bottom and margin(a,y)>.020
                        and ctx.view.facing(a)>.29):
                    run.append(ctx.view.project(loft.point(a,y)))
                else:
                    flush()
            flush()
    if fig.spec.hair.streak_color and not (cut=='swept_waves' and fig.spec.hair.lock_definition>0.):
        # A broad greying temple lock follows the same sculpted scalp as
        # the short cut. Restrict the tint to its physical coverage and
        # follow the direction from the temple toward the rear crown.
        silver = fig.spec.hair.streak_color
        if cut == 'swept_waves':
            # Pigment travels along the actual swept locks, not a screen decal.
            locks=scalp_locks(cut)
            def colored_lock(a,y,index,width=.70):
                f=(y-fig.crown)/fig.hh
                aa=wrap180(a*lateral)
                h,x,u=locks[index].sample(aa,f)
                dominant=field(aa,f)[0]
                return min(margin(a,y)-.004,h-.03,width-abs(x),h-dominant+.14,u-.06,.95-u)
            for index in (0,3,4):
                pt.flat(_polys(ctx,loft,lambda a,y,index=index:colored_lock(a,y,index)),shade(silver,.19),smooth=True)
                pt.flat(_polys(ctx,loft,lambda a,y,index=index:min(colored_lock(a,y,index,.65),.23-field(wrap180(a*lateral),(y-fig.crown)/fig.hh)[1])),silver,smooth=True)
            return
        def temple(a,y):
            f=(y-fig.crown)/fig.hh
            aa=abs(wrap180(a*lateral))
            u=(aa-39.)/111.
            if not 0.<u<1.: return -1.
            center=.19+.37*smoothstep(0.,1.,u)
            # Taper and separate the light into sculpted locks instead of
            # painting an uninterrupted stripe across the temples.
            width=.080*math.sin(math.pi*u)**.65
            _,h,x,_,ownership=params(a,y)
            return min(margin(a,y)-.006,width-abs(f-center),
                       h-.055,ownership+.012)
        pt.flat(_polys(ctx,loft,temple),shade(silver,.25),smooth=True)
        pt.flat(_polys(ctx,loft,lambda a,y:min(temple(a,y)-.007,
                  .58-abs(params(a,y)[2]+.22))),silver,smooth=True)

    if cut in ('side_part','center_part'):
        def crease(a,y,scale=1.):
            f=(y-fig.crown)/fig.hh
            part=scalp_part(cut,f)
            if part is None:
                return -1.
            center,width=part
            d=abs(wrap180(a*lateral-center))
            return min(margin(a,y)-.002,(scale*width-d)/90.)
        pt.flat(_polys(ctx,loft,crease),shade(color,.36))
        # A restrained glimpse of the root color, rather than a white line.
        pt.flat(_polys(ctx,loft,lambda a,y: crease(a,y,.47)),
                mix(shade(color,.24),ctx.skin,.40))


def paint_long_back(ctx: Ctx, pt: Paint, thickness: float, color: str) -> None:
    """A tapered hanging mass behind the head, continuous with its crown.

    Begin under the skull, not at an exposed vertical edge at the temple.
    Keep the existing back-hair bone and its depth convention. The shoulder
    and the nearer face locks cover the transition.
    """
    fig = ctx.fig
    hh = fig.hh
    front = surface(fig,'long',thickness,1.)
    mx = max(k.rx for k in fig.skull.keys)
    # Carry the upper rings' back contour down into a loose central sheet.
    # Start inside the main hair at the nape, then broaden over shoulders.
    start = front.section(fig.fy(.59))
    nape = front.section(fig.fy(.96))
    end = fig.chin + (.70 + 1.9*fig.spec.hair.length)*hh
    shoulder = fig.y_sh
    end = max(end, shoulder+.20*hh)
    back = fig.torso.section(shoulder).rzb
    z = min(-back-.07*hh, nape.cz-.60*nape.rzb)
    keys = [RingKey(start.y,start.rx*.69,.05*hh,start.rzb*.53,0.,start.cz-.40*start.rzb,2.),
            RingKey(nape.y,nape.rx*.91,.08*hh,nape.rzb*.70,0.,nape.cz-.29*nape.rzb,2.),
            RingKey(shoulder,mx+.10*hh,.09*hh,.115*hh,0.,z,2.),
            RingKey(lerp(shoulder,end,.55),mx+.06*hh,.085*hh,.10*hh,0.,z-.025*hh,2.),
            RingKey(lerp(shoulder,end,.86),mx*.86,.07*hh,.08*hh,0.,z-.04*hh,2.),
            RingKey(end,mx*.43,.038*hh,.052*hh,0.,z-.06*hh,2.)]
    def back_lock(a,y):
        u=(y-start.y)/(end-start.y)
        # Shared flowing relief on the back curtain; broad curved locks
        # follow the shoulders and fall to rounded ends.
        phase=(abs(wrap180(a))-15.*math.sin(math.pi*u))/43.
        x=2.*(phase-math.floor(phase+.5))
        h=max(0.,1.-x*x)**1.5*math.sin(math.pi*max(0.,min(1.,u)))**.55
        return h,x
    def ripple(a,y):
        h,_=back_lock(a,y)
        return .028*hh*h
    lf=HairLoft(keys,[ripple],shape_preserving=True)
    def hem(a,y):
        # Stagger the visible ends instead of a straight chopped block.
        depth=.040*hh*(1.+math.cos(math.radians(abs(wrap180(a))*5.)))
        return (end-depth-y)/hh
    pt.region(_polys(ctx,lf,hem),color,outline=.39,smooth=True)
    def plane(a,y):
        f=(y-fig.crown)/hh
        return min(hem(a,y),(-32.-14.*math.cos(f*2)-wrap180(a+ctx.view.yaw))/90.)
    pt.flat(_polys(ctx,lf,plane),shade(color,.18),smooth=True)
    def ridge(a,y):
        h,x=back_lock(a,y)
        return min(hem(a,y)-.015,h-.36,.32-abs(x+.18))
    pt.flat(_polys(ctx,lf,ridge),light(color,.10),smooth=True)


@dataclass
class GatheredMass:
    """A single head-space volume, plus optional weave and band locations.

    The attachment is sampled from the *hair* surface, not the bare skull.
    All heights and widths remain in cm; length and bulk are independent.
    """
    loft: HairLoft
    bands: tuple[tuple[float, float], ...] = ()
    weave: Callable[[float, float], tuple[float, float, float]] | None = None


def gathered_mass(fig: Figure, cut: str, thickness: float) -> GatheredMass:
    if cut not in GATHERED:
        raise ValueError(cut)
    hh = fig.hh
    volume, length = fig.spec.hair.volume, fig.spec.hair.length
    cap = surface(fig, cut, thickness, 1.)
    attach_y = fig.fy(.24 if cut == 'bun' else .37)
    x, _, z = cap.point(180., attach_y)
    if cut == 'bun':
        # A rounded coil, not a disc lying in a single plane. Its anterior
        # third overlaps the cap, so the root is always connected.
        puff = fig.spec.hair.bun_puff
        r = (.148 + .071*volume + .075*puff)*hh
        cy = attach_y-(.28+.60*puff)*r
        cz = z-(.42-.24*puff)*r
        keys = []
        for i in range(25):
            u = -1.+2.*i/24
            radius = math.sqrt(max(0.,1.-u*u))
            keys.append(RingKey(cy+.88*r*u, .96*r*radius,
                                .91*r*radius, .92*r*radius, x, cz, 2.))
        def coils(a,y):
            u=(y-cy)/(.88*r)
            return .045*r*max(0.,1.-u*u)*math.cos(math.radians(3*a)+4*u)
        if puff:
            # Reuse the same dominant-clump field as curly scalp hair, mapped
            # to this compact gathered volume rather than the whole skull.
            field = curl_field(fig, 'curly', -.05)
            def curls(a,y):
                u=(y-cy)/(.88*r)
                f=-.05+.90*(u+1.)/2.
                return .36*r*puff*max(0.,1.-u*u)**.5*field(a,f)[0]
            return GatheredMass(HairLoft(keys,[curls],shape_preserving=True))
        return GatheredMass(HairLoft(keys,[coils],shape_preserving=True))

    # The root is buried in the cap. A narrow gathered neck leads into a
    # flared shoulder of loose hair before it falls and tapers under gravity.
    # Keep the hanging mass behind the torso even at maximum authored length.
    top = attach_y-.14*hh
    tie_top, tie_bottom = attach_y+.012*hh, attach_y+.078*hh
    tail_span = (.64+1.0*length)*hh
    end = tie_bottom+tail_span
    bulk = (.095+.055*volume)*hh
    if cut == 'braid':
        bulk *= .84
    # Fixed-size root and band irrespective of tail length. The top tapers
    # smoothly into the scalp (the old flat tab was exposed in the rear).
    root_rows=((top,0.,cap.point(180.,top)[2]+.028*hh),
               (attach_y-.065*hh,.48,cap.point(180.,attach_y-.065*hh)[2]-.013*hh),
               (tie_top,.53,z-.038*hh),(tie_bottom,.50,z-.10*hh))
    keys=[RingKey(y,bulk*r,bulk*r*.88,bulk*r*.88,x,zz,2.)
          for y,r,zz in root_rows]
    rows=((.10,.75,-.16),(.24,1.00,-.20),(.42,.91,-.19),
          (.64,.70,-.14),(.82,.47,-.07),(.92,.30,-.015),
          (.975,.17,.005),(1.,0.,-.015))
    for u, radius, rear in rows:
        y=tie_bottom+u*tail_span
        zz=z+rear*hh
        if cut=='braid' and u<=.82:
            radius=lerp(.94,.48,u/.82)*smoothstep(0.,.12,u)+.50*(1.-smoothstep(0.,.12,u))
        if y>fig.y_sh-.12*hh:
            sec=fig.torso.section(y)
            clearance=sec.cz-sec.rzb-.065*hh-bulk*radius*(1.6 if cut=='braid' else 1.08)
            zz=lerp(zz,min(zz,clearance),smoothstep(fig.y_sh-.12*hh,fig.y_sh+.17*hh,y))
        keys.append(RingKey(y,bulk*radius,bulk*radius*.88,bulk*radius*.88,x,zz,2.))
    # A tie at the narrow neck (and one near the tip of a braid). They are
    # coverage bands on this same volume, not side-view discs.
    bands=((tie_top,tie_bottom),)
    base=HairLoft(keys,shape_preserving=True)
    if cut=='ponytail':
        def locks(a,y):
            u=(y-top)/(end-top)
            return .085*base.section(y).rx*math.cos(math.radians(3*a)+2.8*u)*smoothstep(.10,.26,u)
        return GatheredMass(HairLoft(keys,[locks],shape_preserving=True),bands)

    return braided_mass(keys,bands,tie_bottom,tail_span,length,hh)


def braided_mass(keys, bands, tie_bottom, tail_span, length, hh, *, lateral=1., cycles=None):
    """Shared interweaving envelope; also used by each of the twin braids."""
    base=HairLoft(keys,shape_preserving=True)
    end=tie_bottom+tail_span
    # Three continuous strand centerlines weave left/right and alternately
    # over/under one another in depth. Their overlapping round sections
    # form a connected outer envelope. Compute the exposed strand on each
    # radial ray; the same data drives both the silhouette and crease colors.
    cycles=1.35+1.15*length if cycles is None else cycles
    @lru_cache(maxsize=256)
    def section(y):
        return base.section(y)

    @lru_cache(maxsize=16384)
    def radii(a,y):
        u=(y-tie_bottom)/tail_span
        r=section(y).rx
        if r<=1e-9: return (0.,0.,0.)
        weave=smoothstep(0.,.16,u)*(1.-smoothstep(.85,.94,u))
        theta=math.radians(a*lateral)
        sa,ca=math.sin(theta),math.cos(theta)
        rr=[]
        for i in range(3):
            phase=2*math.pi*(cycles*u+i/3.)
            dx=.72*r*weave*math.sin(phase)
            dz=.54*r*weave*math.sin(2*phase)
            # Round strand cross section. The root/end share one envelope.
            sr=r*(1.-.28*weave)
            along=dx*sa+dz*ca
            across=dx*ca-dz*sa
            # A ray that misses this strand has no radial intersection.
            rr.append(max(0.,along+math.sqrt(max(0.,sr*sr-across*across)))
                      if abs(across)<=sr else 0.)
        return tuple(rr)
    def relief(a,y):
        return max(radii(a,y))-section(y).rx
    # Use circular nominal rings; radii() supplies the true outer envelope.
    keys=[RingKey(k.y,k.rx,k.rx,k.rx,k.cl,k.cz,2.) for k in keys]
    bands+=((end-.135*hh,end-.075*hh),)
    return GatheredMass(HairLoft(keys,[relief],shape_preserving=True),bands,radii)


def twin_braids(fig: Figure, thickness: float) -> tuple[GatheredMass,GatheredMass]:
    """Two independently attached, mirror-symmetric braids.

    Each tie starts just behind the ear. The braid falls beside the neck
    before draping over the front of the shoulder. Length changes only
    the hanging sections, not the roots.
    """
    hh=fig.hh
    cap=surface(fig,'twin_braids',thickness,1.)
    length=fig.spec.hair.length
    bulk=(.067+.033*fig.spec.hair.volume)*hh
    attach=fig.fy(.53)
    tie_top,tie_bottom=attach+.040*hh,attach+.095*hh
    span=(.76+1.16*length)*hh
    masses=[]
    for sign in (-1.,1.):
        a=sign*116.
        x,_,z=cap.point(a,attach)
        top=attach-.12*hh
        root=cap.point(a,top,-.026*hh)
        mid=cap.point(a,attach-.050*hh)
        tie_x=sign*(abs(x)+.025*hh)
        tie_z=z-.028*hh
        keys=[RingKey(top,0.,0.,0.,root[0],root[2],2.),
              RingKey(attach-.050*hh,bulk*.63,bulk*.63,bulk*.63,mid[0],mid[2],2.),
              RingKey(tie_top,bulk*.54,bulk*.54,bulk*.54,tie_x,tie_z,2.),
              RingKey(tie_bottom,bulk*.53,bulk*.53,bulk*.53,tie_x,tie_z,2.)]
        for u,r in ((.08,.90),(.20,.95),(.42,.82),(.64,.68),(.82,.53),(.91,.44),(.97,.25),(1.,0.)):
            y=tie_bottom+u*span
            # Splay slightly around the nape, then fall vertically with a
            # small return at the tip. Preserve the same roots in all views.
            cx=sign*(abs(tie_x)+hh*(.13*smoothstep(0.,.36,u)-.045*smoothstep(.72,1.,u)))
            # Route the braid in physical head-height units so changing its
            # length does not change the root or its shoulder transition.
            q=(y-tie_bottom)/hh
            zz=lerp(tie_z,.20*hh,smoothstep(.06,.78,q))
            if y>fig.y_sh-.22*hh:
                sec=fig.torso.section(y)
                # Front clearance over clothing. At the shoulder the tail
                # is outside the neck; below it the braid rests on the chest.
                clear=sec.cz+sec.rzf+.025*hh+1.45*bulk*r
                zz=lerp(zz,max(zz,clear),smoothstep(fig.y_sh-.22*hh,fig.y_sh+.12*hh,y))
            keys.append(RingKey(y,bulk*r,bulk*r,bulk*r,cx,zz,2.))
        masses.append(braided_mass(keys,((tie_top,tie_bottom),),tie_bottom,
                                     span,length,hh,lateral=sign,cycles=2.1+1.8*length))
    return tuple(masses)


def paint_gathered(ctx: Ctx, pt: Paint, cut: str, thickness: float, color: str) -> None:
    paint_gathered_mass(ctx,pt,cut,gathered_mass(ctx.fig,cut,thickness),color)


def paint_gathered_mass(ctx: Ctx, pt: Paint, cut: str, mass: GatheredMass, color: str) -> None:
    lf=mass.loft
    span=lf.bottom-lf.top
    def u(y): return (y-lf.top)/span
    # Use the ordinary projected-loft pipeline and flat color shapes. No
    # view-specific pictures, raster masks, or extra rig bones are required.
    pt.region(_polys(ctx,lf,None),color,outline=.39)
    def shadow(a,y):
        return (-28.-18.*math.sin(math.pi*u(y))-wrap180(a+ctx.view.yaw))/95.
    pt.flat(_polys(ctx,lf,shadow),shade(color,.24))
    if cut=='braid':
        assert mass.weave is not None
        r=mass.weave
        # Paint separate exposed strand masses; no stacked capsule outlines.
        # The darker contact boundary narrows to nothing at the gathered ends.
        for i,tint in enumerate((light(color,.13),shade(color,.12),light(color,.035))):
            def exposed(a,y,i=i):
                rr=r(a,y)
                gap=rr[i]-max(rr[j] for j in range(3) if j!=i)
                return min(gap/ctx.fig.hh-.004,u(y)-.145,.91-u(y))
            pt.flat(_polys(ctx,lf,exposed),tint)
        def creases(a,y):
            rr=sorted(r(a,y))
            return min(.007-(rr[-1]-rr[-2])/ctx.fig.hh,u(y)-.23,.88-u(y))
        pt.flat(_polys(ctx,lf,creases),shade(color,.35))
    elif cut=='bun' and ctx.fig.spec.hair.bun_puff:
        field=curl_field(ctx.fig,'curly',-.05)
        def crest(a,y):
            h,x,v,gap=field(a,-.05+.90*u(y))
            return min(h-.25,.22-v, x+.44, .30-x, u(y)-.04,.96-u(y))
        def seam(a,y):
            h,x,v,gap=field(a,-.05+.90*u(y))
            return min(h-.055,.14-gap,u(y)-.05,.95-u(y))
        pt.flat(_polys(ctx,lf,seam),shade(color,.13))
        pt.flat(_polys(ctx,lf,crest),light(color,.075))
        # Curved highlights within each clump, sampled on the same mass.
        for c in curl_sites(ctx.fig.spec.seed,'curly',-.05):
            if c.lift < .90: continue
            for sign in ((1.,) if c.angle in (0.,180.) else (-1.,1.)):
                run=[]
                def flush():
                    if len(run)>=7:
                        pt.line(run,light(color,.15),ctx.fig.hh*.012,fixed=True)
                    run.clear()
                for i in range(21):
                    theta=math.radians(-160.+240.*i/20.)
                    radius=lerp(.66,.30,i/20.)
                    x,v=radius*math.cos(theta),radius*math.sin(theta)
                    a=sign*(c.angle+c.width*(x+c.lean*v))
                    f=c.height+c.radius*v
                    y=lf.top+span*(f+.05)/.90
                    h=field(a,f)[0]
                    own=c.lift*(1.-x*x-v*v)**1.10
                    if abs(a)<=180. and lf.top<y<lf.bottom and ctx.view.facing(a)>.42 and h-own<.05:
                        run.append(ctx.p(lf.point(a,y)))
                    else:flush()
                flush()
    else:
        # Broad highlights and narrow folds follow the tied hair's direction.
        # On the bun the tracks wind around the three-dimensional coil.
        for a0 in (-120.,-35.,45.,130.):
            def fold(a,y,a0=a0):
                f=u(y)
                center=a0+(150.*(f-.5) if cut=='bun' else 28.*math.sin(math.pi*f))
                w=(17. if cut=='bun' else 12.)*math.sin(math.pi*f)**.8
                return (w-abs(wrap180(a-center)))/90.
            pt.flat(_polys(ctx,lf,fold),light(color,.12))
        if cut=='bun':
            for a0 in (-85.,5.,95.,185.):
                def groove(a,y,a0=a0):
                    f=u(y)
                    return min((4.-abs(wrap180(a-a0-150.*(f-.5))))/90.,f-.12,.88-f)
                pt.flat(_polys(ctx,lf,groove),shade(color,.20))
    for y0,y1 in mass.bands:
        def band(a,y,y0=y0,y1=y1):
            return min(y-y0,y1-y)/ctx.fig.hh
        pt.region(_polys(ctx,lf,band),ctx.fig.spec.outfit.accent_color,outline=.16)


def fitted_cap_crown(fig: Figure, shell: Loft, cuts: tuple[str, ...]) -> Loft:
    """Fit a soft cap to the actual raised scalp locks, not a nominal offset.

    Hats and hair are separate wardrobe tracks, so the crown encloses every
    eligible cut in the wardrobe and remains symmetric in all facing rows.
    Keep the original crown profile wherever it already clears the hair.
    The new keys are a smooth enclosing section, not individual lock bumps.
    """
    from .headdraw import hair_thickness

    if not any(cut in SCULPTED | CURLY and supported(fig, cut) for cut in cuts):
        return shell
    hairs = [surface(fig, cut, hair_thickness(fig, cut), 1.)
             for cut in sorted(set(cuts)) if supported(fig, cut)]
    pad = .018*fig.hh
    bottom = fig.fy(.46)
    top = min(shell.top, *(hair.top-pad for hair in hairs))
    levels = {lerp(top, bottom, i/48.) for i in range(49)}
    levels.update(hair.top for hair in hairs if top < hair.top < bottom)
    levels.update(k.y for k in shell.keys if top < k.y < bottom)
    keys = []
    for y in sorted(levels):
        # Map the original cap to the new top, retaining its band position.
        base = shell.section(lerp(shell.top,bottom,(y-top)/(bottom-top)))
        cz = base.cz
        if y == top:
            keys.append(RingKey(y,0.,0.,0.,0.,cz,2.))
            continue
        cloud = [p for hair in hairs if hair.top <= y <= hair.bottom
                 for _,p in hair.ring(y)]
        # The outline above a tall lock is already provided by the extra
        # crown height. A small horizontal allowance covers sampling and ink.
        rx, front, rear = base.rx, base.rzf, base.rzb
        if cloud:
            rx = max(rx, max(abs(p[0]) for p in cloud)+pad)
            front = max(front,max(p[2]-cz for p in cloud)+pad)
            rear = max(rear,max(cz-p[2] for p in cloud)+pad)
            sq = max(2.,base.sq)
            scale = max(1., max(((abs(p[0])/rx)**sq +
                                 (abs(p[2]-cz)/(front if p[2]>=cz else rear))**sq)**(1./sq)
                                for p in cloud))
            rx,front,rear = rx*scale,front*scale,rear*scale
        keys.append(RingKey(y,rx,front,rear,0.,cz,max(2.,base.sq)))
    return Loft(keys,shape_preserving=True)
