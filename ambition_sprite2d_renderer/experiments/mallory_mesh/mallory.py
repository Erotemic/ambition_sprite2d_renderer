"""Standalone code-rendered Mallory art prototype (not a production rig).
Surface-attached graphic strokes have output-space width, not UV-space width.
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import head as sculpt
from . import geometry as geo
from .body import solve_arm, sleeve_path, hand_meshes, full_projection
from .geometry import Mesh, triangles, subdivide
from ...targets._authority_insignia import CONTOURS
INK = (34, 22, 48)
LASH = (29, 23, 38)
BROW = (96, 37, 39)
LIP = (127, 50, 53)
NOSE = (164, 103, 89)
# Each row is shadow, base, highlight. Material 2 deliberately uses flat ink
# when painted (glasses and boot soles). Gold is shared by trim and insignia.
PAL = np.array([
    [[212,175,157],[238,208,186],[243,222,207]],  # skin
    [[104,26,40],[164,44,50],[190,46,54]],      # hair
    [[26,22,40],[44,42,56],[73,64,76]],        # ink
    [[150,104,48],[222,176,84],[244,208,113]], # gold
    [[113,71,37],[150,104,48],[206,149,65]],   # brass shadow
    [[117,124,141],[170,176,190],[205,216,218]], # metal
    [[20,26,51],[31,43,80],[55,71,119]],       # navy coat
    [[15,20,40],[25,32,60],[40,51,86]],        # collar
    [[172,152,144],[233,216,197],[255,244,226]], # ivory
    [[36,27,47],[59,40,57],[86,52,66]],        # waistcoat
    [[23,19,36],[37,30,49],[59,47,65]],        # glove / boot
    [[100,25,41],[153,38,50],[193,54,62]],     # sculptural locks
    [[48,34,57],[76,53,76],[105,70,90]],      # coat lining
    [[20,26,51],[31,43,80],[55,71,119]],      # separate sleeve material
    *([[[23,19,36],[37,30,49],[59,47,65]]]*5), # visible finger boundaries
], dtype=np.uint8)


def ring(rows, n=24):
    return geo.ring_mesh([np.array([(x + rx * math.sin(a), y, z + rz * math.cos(a)) for a in np.arange(n) * 2 * np.pi / n]) for x, y, z, rx, rz in rows])

def rod(a, b, r, mat, meshes, n=12):
    a, b = (np.array(a, float), np.array(b, float))
    axis = b - a
    if np.linalg.norm(axis) < 1e-08:
        return
    axis /= np.linalg.norm(axis)
    ref = np.array([0.0, 1.0, 0.0]) if abs(axis[1]) < 0.9 else np.array([0.0, 0.0, 1.0])
    u = np.cross(axis, ref)
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    meshes.append((geo.ring_mesh([np.array([p + r * (u * math.cos(t) + v * math.sin(t)) for t in np.arange(n) * 2 * np.pi / n]) for p in (a, b)]), mat))

def panel(points, mat, meshes):
    p = np.array(points, float)
    meshes.append((Mesh(p, (tuple(range(len(p))),)), mat))

def trim(points, mat, meshes, r=0.012):
    for a, b in zip(points, points[1:]):
        rod(a, b, r, mat, meshes)

def insignia(meshes, center, right, down, scale):
    """Project the canonical GA seal's two authored concave contours.

    Ear clipping preserves the negative space of the omega and lambda.
    The emblem is a physical flat detail, not a camera-facing sticker.
    """
    center, right, down = map(lambda x: np.asarray(x, dtype=float), (center, right, down))
    for contour in CONTOURS:
        vertices = np.array([center + scale * (x * right + y * down) for x, y in contour])
        meshes.append((Mesh(vertices, geo.triangulate_contour(contour)), 3))

def hair():
    """Asymmetric sweep: rounded rear crown and a localized raised forelock."""
    m = sculpt.angular_hair()
    v = m.vertices.copy()
    n = 16
    for j in range(6):
        for k in range(n):
            i = j*n+k
            theta = 2*np.pi*k/n
            def lobe(a, w):
                return math.exp(-(math.atan2(math.sin(theta-a), math.cos(theta-a))/w)**2)
            peak, sweep, rear = lobe(.38,.47), lobe(-.46,.82), lobe(np.pi,1.13)
            if j == 0:
                v[i,0] *= .88+.15*sweep
                v[i,1] += .025-.107*peak-.060*sweep-.045*rear
                v[i,2] = .98*v[i,2]+.047*peak+.020*sweep
            elif j == 1:
                v[i,1] -= .014+.096*peak+.045*sweep+.045*rear
                v[i,2] += .044*peak+.027*sweep
                v[i,0] *= 1.015+.035*sweep
            elif j == 2:
                v[i,1] -= .060*peak+.024*sweep
                v[i,2] += .024*peak+.020*sweep
            elif j == 3:
                v[i,1] -= .028*peak
                v[i,2] += .018*sweep
    return subdivide(Mesh(v, m.faces))


def hair_tail():
    # S-shaped mass with a swept, tapered end rather than a straight leaf.
    rows = [(-.024,.48,-.278,.094,.083),(-.052,.59,-.345,.122,.105),
            (-.090,.70,-.414,.142,.112),(-.141,.82,-.463,.136,.103),
            (-.145,.94,-.490,.122,.089),(-.102,1.045,-.502,.101,.071),
            (-.032,1.125,-.481,.078,.053),(.025,1.159,-.421,.041,.033),
            (.035,1.137,-.388,.009,.010)]
    return geo.tube(rows, n=16)


def swept_forelock():
    """A broad sculpted lock flowing from temple up to the crown.

    Rings are oriented across the path, not horizontally. The width tapers
    toward each root so the lock merges with the crown instead of forming a
    stack of separate hair bulbs.
    """
    points = [(-.281,.304,.185),(-.245,.267,.251),(-.174,.212,.338),
              (-.071,.154,.380),(.039,.090,.405),(.131,.042,.390),
              (.181,.067,.303),(.187,.110,.247)]
    radii = [(.025,.027),(.059,.042),(.081,.045),(.095,.047),
             (.080,.046),(.053,.039),(.034,.031),(.012,.012)]
    parts = []
    limb(points, radii, 11, parts, n=12)
    return subdivide(parts[0][0])


def temple_lock(sign):
    """Swept curl rooted in the cap, ending beside the ear."""
    if sign < 0:
        points = [(-.246,.225,.176),(-.295,.285,.201),(-.307,.359,.175),
                  (-.283,.421,.139),(-.251,.445,.155)]
        radii = [(.070,.048),(.063,.057),(.048,.046),(.028,.031),(.009,.011)]
    else:
        points = [(.235,.247,.171),(.292,.306,.178),(.298,.365,.151),
                  (.280,.402,.128),(.258,.419,.142)]
        radii = [(.043,.036),(.045,.043),(.031,.034),(.021,.024),(.008,.009)]
    meshes = []
    limb(points, radii, 11, meshes, n=12)
    return subdivide(meshes[0][0])


GLASSES_RIM = ((.055,.431),(.083,.401),(.224,.401),(.260,.420),
               (.242,.501),(.079,.505),(.055,.431))


TAIL_ROOT = (-.052,float(sculpt.yfinal(.59)),-.345)


def ponytail_scene():
    """Separate tail and tie with their shared physical attachment point."""
    mesh = hair_tail()
    v = mesh.vertices.copy()
    v[:,1] = sculpt.yfinal(v[:,1])
    return [(Mesh(v,mesh.faces),1),
            (geo.ellipsoid(TAIL_ROOT,(.134,.039,.115)),3)]


def head_scene(glasses=True, *, include_tail=True):
    meshes = []
    head = sculpt.make_head()
    v = head.vertices.copy()
    v[:, 2] = np.where((v[:, 1] > 0.46) & (v[:, 1] < 0.7) & (v[:, 2] > 0.31), 0.31 + (v[:, 2] - 0.31) * 0.80, v[:, 2])
    head = Mesh(v, head.faces)
    for m, mat in [(head, 0), (hair(), 1), (swept_forelock(), 11), (temple_lock(-1), 11), (temple_lock(1), 11)]:
        v = m.vertices.copy()
        v[:, 1] = sculpt.yfinal(v[:, 1])
        meshes.append((Mesh(v, m.faces), mat))
    if include_tail:
        meshes.extend(ponytail_scene())
    for s in (-1, 1):
        meshes.append((geo.ellipsoid((s * 0.3, 0.49, 0.008), (0.045, 0.074, 0.06)), 0))
        meshes.append((geo.ellipsoid((s * 0.331, 0.522, 0.045), (0.022, 0.048, 0.048)), 4))
        meshes.append((geo.ellipsoid((s * 0.346, 0.522, 0.047), (0.018, 0.039, 0.039)), 3))
    if glasses:
        head = meshes[0][0]
        project = Surface(head)
        rims = []
        for s in (-1, 1):
            coords = [(0.055,.431),(.083,.409),(.224,.410),(.259,.426),
                      (.241,.499),(.079,.505),(.055,.431)]
            pts = []
            for x, y in coords:
                p = project.point(s * x, y)
                p[2] += 0.037
                pts.append(p)
            trim(pts, 2, meshes, 0.0100)
            outer = pts[3]
            trim([outer, (s * 0.302, 0.433, 0.136), (s * 0.334, 0.454, 0.025)], 2, meshes, 0.0105)
            rims.append(pts)
        trim([rims[0][0], (0, 0.422, 0.3), rims[1][0]], 2, meshes, 0.0105)
    return meshes

def shoulder_boards(meshes):
    """Lay the shoulder boards on the top of the actual torso/sleeve mesh.

    The source geometry differs between the hanging-arm and posed studies.
    Projecting onto the assembled garment avoids intersecting either sleeve.
    """
    tri = np.concatenate([m.vertices[triangles(m)] for m, mat in meshes if mat in (6, 13)])
    a = tri[:, 0]
    u, v = tri[:, 1] - a, tri[:, 2] - a
    det = u[:, 0]*v[:, 2] - u[:, 2]*v[:, 0]
    valid = np.abs(det) > 1e-10
    den = np.where(valid, det, 1.)

    def point(x, z):
        dx, dz = x-a[:, 0], z-a[:, 2]
        b = (dx*v[:, 2]-dz*v[:, 0])/den
        c = (u[:, 0]*dz-u[:, 2]*dx)/den
        hit = valid & (b >= -1e-8) & (c >= -1e-8) & (b+c <= 1+1e-8)
        if not hit.any():
            raise ValueError("shoulder board is outside the coat")
        y = (a[:, 1]+b*u[:, 1]+c*v[:, 1])[hit].min()
        return np.array([x, y-.016, z])

    for sign in (-1, 1):
        xs = np.linspace(.232, .425, 7)*sign
        zs = np.linspace(-.063, .063, 5)
        verts = np.array([point(x,z) for x in xs for z in zs])
        n = len(zs)
        faces = tuple((j*n+k,(j+1)*n+k,(j+1)*n+k+1,j*n+k+1)
                      for j in range(len(xs)-1) for k in range(n-1))
        meshes.append((Mesh(verts, faces), 7))
        for edge in (verts[::n],verts[n-1::n],verts[:n],verts[-n:]):
            trim(edge, 3, meshes, .009)
        x,y,z = point(sign*.265,0.)
        meshes.append((geo.ellipsoid((x,y-.008,z),(.021,.014,.021)),3))
        for x in (.322,.354):
            trim([point(sign*x,-.042),point(sign*x,.042)],3,meshes,.006)


def coat_scene(*, sleeves=True):
    m = []
    m.append((ring([(0, 0.735, 0.025, 0.105, 0.1), (0, 0.88, 0.012, 0.109, 0.1), (0, 1.06, 0.018, 0.115, 0.1), (0, 1.17, 0.03, 0.143, 0.13)]), 0))
    m.append((ring([(0, 1.05, -0.025, 0.145, 0.13), (0, 1.12, -0.024, 0.32, 0.17), (0, 1.2, -0.018, 0.43, 0.19), (0, 1.42, 0.018, 0.35, 0.218), (0, 1.64, 0.025, 0.263, 0.168), (0, 1.91, 0.02, 0.29, 0.17), (0, 2.06, 0.02, 0.3, 0.175)]), 6))
    if sleeves:
        add_arms(m, 'neutral')
        shoulder_boards(m)
    for s in (-1, 1):
        collar = [(s * 0.078, 1.115, 0.172), (s * 0.116, 0.963, 0.106), (s * 0.247, 0.997, 0.02), (s * 0.274, 1.185, 0.13), (s * 0.219, 1.293, 0.208), (s * 0.14, 1.213, 0.212)]
        panel(collar, 7, m)
        trim(collar[:4], 3, m, 0.016)
        lapel = [(s * 0.26, 1.19, 0.164), (s * 0.187, 1.25, 0.218), (s * 0.266, 1.35, 0.198), (s * 0.107, 1.57, 0.235), (s * 0.092, 1.38, 0.242)]
        panel(lapel, 7, m)
        trim(lapel[1:4], 3, m, .013)
        # Small lighter inner facing and fine seam separate the lapel from
        # the jacket; the major gold edge remains the primary visual line.
        facing = [(s*.188,1.265,.226),(s*.245,1.35,.207),
                  (s*.111,1.545,.239),(s*.112,1.397,.244)]
        panel(facing,6,m)
        trim([lapel[0],lapel[1]],7,m,.008)
    panel([(-0.095, 1.35, 0.237), (0.095, 1.35, 0.237), (0.1, 1.61, 0.205), (0.079, 2.06, 0.203), (-0.079, 2.06, 0.203), (-0.1, 1.61, 0.205)], 9, m)
    # A broad folded jabot, with a central knot and asymmetric descending
    # silk leaves. All points are in garment space and depth-tested.
    folds = [(-.081,1.105,.207),(-.028,1.100,.237),(0,1.164,.260),
             (.036,1.102,.237),(.079,1.116,.210),(.126,1.371,.281),
             (.060,1.407,.298),(.010,1.494,.285),(-.061,1.421,.300),
             (-.132,1.408,.265)]
    for ids in [(0,1,2,8,9),(1,2,7,8),(2,3,6,7),(3,4,5,6)]:
        panel([folds[i] for i in ids],8,m)
    panel([(-.025,1.120,.245),(.028,1.122,.248),(.044,1.181,.266),
           (0,1.211,.274),(-.042,1.181,.263)],8,m)
    trim([folds[1],folds[2],folds[7]],8,m,.007)
    m.append((geo.ellipsoid((0, 1.248, 0.294), (0.094, 0.094, 0.023)), 3))
    m.append((geo.ellipsoid((0, 1.248, 0.316), (0.074, 0.074, 0.014)), 7))
    insignia(m, (0, 1.248, 0.334), (1, 0, 0), (0, 1, 0), 0.06)
    for y, z in [(1.51, 0.228), (1.67, 0.204), (1.83, 0.204), (1.99, 0.204)]:
        m.append((geo.ellipsoid((0,y,z+.009),(.025,.025,.012)),4))
        m.append((geo.ellipsoid((0,y,z+.020),(.018,.018,.009)),3))
    return m

def limb(points, radii, mat, meshes, n=14):
    """Loft cross sections normal to a polyline, with a continuous sleeve."""
    points = np.array(points, float)
    rings = []
    for i, (p, (rx, rz)) in enumerate(zip(points, radii)):
        axis = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        axis /= np.linalg.norm(axis)
        ref = np.array([1.0, 0.0, 0.0])
        u = ref - axis * (ref @ axis)
        if np.linalg.norm(u) < 0.05:
            u = np.array([0.0, 0.0, 1.0]) - axis * axis[2]
        u /= np.linalg.norm(u)
        v = np.cross(u, axis)
        v /= np.linalg.norm(v)
        rings.append(np.array([p + rx * u * math.cos(t) + rz * v * math.sin(t) for t in np.arange(n) * 2 * np.pi / n]))
    meshes.append((geo.ring_mesh(rings), mat))

def cuff(meshes, forearm, wrist):
    """Dark turned-back cuff with brass piping, fixed to the posed sleeve."""
    a, b = (np.asarray(forearm), np.asarray(wrist))
    direction = b - a
    direction /= np.linalg.norm(direction)
    back = b - 0.079 * direction
    end = b - 0.005 * direction
    limb([back, end], [(0.060, 0.069), (0.056, 0.063)], 7, meshes)
    for p, rx, rz in [(back, 0.063, 0.072), (end, 0.059, 0.066)]:
        limb([p - 0.006 * direction, p + 0.006 * direction], [(rx, rz), (rx, rz)], 3, meshes)
    outward = np.array([0.0, 0.0, 1.0])
    outward -= direction * (direction @ outward)
    if np.linalg.norm(outward) < 1e-8:
        outward = np.array([1., 0., 0.]) - direction * direction[0]
    outward /= np.linalg.norm(outward)
    meshes.append((geo.ellipsoid((back + end) * 0.5 + 0.071 * outward, (0.015, 0.015, 0.012)), 3))

UPPER_ARM = .515
FOREARM = .475
ARM_POSES = ('neutral', 'dossier', 'gesture', 'explain')


def arm_pose(side, pose):
    """Author wrist and hand intent; derive elbow from fixed bone lengths."""
    if side not in (-1, 1) or pose not in ARM_POSES:
        raise ValueError((side, pose))
    shoulder=(side*.355,1.195,-.020)
    wrist=(side*.404,2.135,.038)
    pole=(side*.78,.16,-.18)
    direction=(side*-.11,1.,.15)
    normal=(0.,-.14,.99)
    curl, spread=.18,.05
    if side==1 and pose=='dossier':
        wrist=(.387,1.632,.438)
        pole=(.82,.92,-.40)
        direction=(-.86,-.04,.18)
        normal=(0.,-.26,.97)
        curl, spread=.25,.05
    elif side==1 and pose=='gesture':
        wrist=(.786,1.420,.372)
        pole=(.02,.98,-.24)
        direction=(.84,-.22,.34)
        normal=(0.,-.28,.96)
        curl, spread=.07,.23
    elif side==1 and pose=='explain':
        wrist=(.812,1.422,.366)
        pole=(.05,1.,-.24)
        direction=(.82,-.18,.36)
        normal=(0.,-.24,.97)
        curl, spread=.10,.22
    elif side==-1 and pose=='explain':
        wrist=(-.606,1.608,.408)
        pole=(-.40,.94,-.26)
        direction=(-.78,-.24,.34)
        normal=(0.,-.24,.97)
        curl, spread=.12,.21
    return solve_arm(shoulder,wrist,pole,UPPER_ARM,FOREARM), direction, normal, curl, spread


def add_arms(meshes, pose):
    for side in (-1,1):
        arm, direction, normal, curl, spread = arm_pose(side,pose)
        path=sleeve_path(arm)
        radii=[(.100,.114),(.098,.109),(.086,.096),(.076,.086),(.075,.084),
               (.074,.082),(.065,.074),(.054,.061),(.048,.055)]
        limb(path,radii,13,meshes,n=16)
        cuff(meshes,arm.elbow,arm.wrist)
        meshes.extend(hand_meshes(arm.wrist,direction,normal,side,10,curl=curl,spread=spread,
                                   finger_materials=tuple(range(14,19))))


def uniform_full(pose='dossier'):
    m = coat_scene(sleeves=False)
    rows = [(1.62,.280,.184,.025,.12),(1.91,.324,.211,.005,.24),
            (2.32,.365,.227,-.035,.43),(2.72,.410,.254,-.079,.60),
            (3.08,.456,.274,-.113,.76)]
    nr = 25
    vs = []
    for y, rx, rz, z, gap in rows:
        for t in np.linspace(gap, math.tau - gap, nr):
            # The lower coat edge sweeps down behind her rather than a level slab.
            hem = .085 * max(0.,(y-2.32)/.76) * (1.-math.cos(t))/2.
            vs.append((rx*math.sin(t),y+hem,z+rz*math.cos(t)))
    faces = [(j * nr + k, j * nr + k + 1, (j + 1) * nr + k + 1, (j + 1) * nr + k) for j in range(len(rows) - 1) for k in range(nr - 1)]
    m.append((Mesh(np.array(vs),tuple(faces)),6))
    # Inner facing with a real thickness near the opening. It is a narrow
    # strip, not an independent coat, and follows the same authored points.
    for k, inward in ((0,1),(nr-1,-1)):
        edge = np.array([vs[j*nr+k] for j in range(len(rows))])
        inside = np.array([vs[j*nr+k+inward] for j in range(len(rows))])
        inner = edge + .48*(inside-edge)
        # Put the lining just inside the garment; side with legs occludes it.
        edge[:,2] -= .006; inner[:,2] -= .012
        pts = np.concatenate([edge,inner]); n=len(edge)
        m.append((Mesh(pts,tuple((j,j+1,j+1+n,j+n) for j in range(n-1))),12))
    for k in (0, nr - 1):
        trim([vs[j * nr + k] for j in range(len(rows))], 3, m, 0.012)
    trim(vs[-nr:], 3, m, 0.016)
    # The rear waist tab follows the curvature of the coat. Its frontward
    # face is hidden under the garment; its visible surface sits just proud.
    def back_at(y,x):
        ys = [r[0] for r in rows]
        rx = np.interp(y,ys,[r[1] for r in rows])
        rz = np.interp(y,ys,[r[2] for r in rows])
        z = np.interp(y,ys,[r[3] for r in rows])
        return z-rz*np.sqrt(max(0.,1-(x/rx)**2))-.016
    xs = np.linspace(-.177,.177,7)
    tab = np.array([(x,y,back_at(y,x)) for y in (1.64,1.735) for x in xs])
    n = len(xs)
    m.append((Mesh(tab,tuple((j,j+1,j+1+n,j+n) for j in range(n-1))),7))
    trim(tab[n:],3,m,.009)
    for sign in (-1,1):
        x,y=sign*.133,1.687
        m.append((geo.ellipsoid((x,y,back_at(y,x)-.008),(.020,.020,.014)),3))
    seam = [(0,1.75,back_at(1.75,0.))]+[(0,y+.085*max(0.,(y-2.32)/.76),z-rz-.006) for y,rx,rz,z,gap in rows[1:]]
    trim(seam,7,m,.009)
    for s in (-1, 1):
        dx = s * 0.144
        m.append((ring([(dx, 1.82, 0.011, 0.144, 0.155), (dx, 2.1, 0.016, 0.139, 0.141), (dx + s * 0.025, 2.57, 0.035, 0.107, 0.11), (dx + s * 0.032, 3.04, 0.028, 0.092, 0.089), (dx + s * 0.042, 3.38, 0.019, 0.078, 0.079)]), 10))
        m.append((ring([(dx + s * 0.035, 2.98, 0.025, 0.102, 0.103), (dx + s * 0.041, 3.16, 0.022, 0.1, 0.1), (dx + s * 0.05, 3.52, 0.018, 0.081, 0.083), (dx + s * 0.047, 3.8, 0.023, 0.075, 0.081)]), 10))
        # Leather boot foot: a sloped instep and narrow heel, with the
        # sole split into a forefoot and heel. No rectangular toe slab.
        bx = dx+s*.047
        m.append((ring([(bx,3.69,.036,.079,.091),
                        (bx,3.77,.062,.085,.133),
                        (bx,3.85,.112,.094,.173),
                        (bx,3.935,.121,.091,.184),
                        (bx,3.955,.126,.088,.180)],n=16),10))
        m.append((ring([(bx,3.937,.162,.093,.148),
                        (bx,3.974,.167,.094,.146)],n=16),2))
        m.append((ring([(bx,3.865,-.033,.068,.069),
                        (bx,3.985,-.040,.071,.068)],n=12),2))
        m.append((ring([(dx+s*.035,2.99,.025,.105,.107),
                        (dx+s*.035,3.035,.025,.105,.107)]),7))
        # Small brass closure on the outside of the shaft.
        m.append((geo.ellipsoid((dx+s*.122,3.10,.041),(.012,.025,.026)),4))
    add_arms(m,pose)
    shoulder_boards(m)
    if pose != 'dossier':
        return m
    q = np.array([(0.09, 1.28, 0.331), (0.35, 1.32, 0.368), (0.3, 1.66, 0.43), (0.04, 1.62, 0.392)])
    vv = np.concatenate([q, q + np.array([0, 0, 0.035])])
    m.append((Mesh(vv, ((0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0))), 7))
    trim([tuple(vv[i]) for i in (4,5,6,7,4)],3,m,.006)
    spine_a,spine_b = vv[4],vv[7]
    trim([spine_a+.07*(vv[5]-vv[4]),spine_b+.07*(vv[6]-vv[7])],5,m,.006)
    cen = vv[4:].mean(axis=0)
    u = vv[5] - vv[4]
    u /= np.linalg.norm(u)
    v = vv[7] - vv[4]
    v -= u * (v @ u)
    v /= np.linalg.norm(v)
    normal = np.cross(u, v)
    normal *= 1 if normal[2] >= 0 else -1
    insignia(m, cen + 0.009 * normal, u, v, 0.072)
    return m

class Surface:
    """Front ray intersection for a mark defined in head-local x,y coordinates."""

    def __init__(self, mesh):
        self.tri = mesh.vertices[triangles(mesh)]
        self.a = self.tri[:, 0]
        self.u = self.tri[:, 1] - self.a
        self.v = self.tri[:, 2] - self.a
        self.det = self.u[:, 0] * self.v[:, 1] - self.u[:, 1] * self.v[:, 0]

    def point(self, x, y):
        y = float(sculpt.yfinal(y))
        dx = x - self.a[:, 0]
        dy = y - self.a[:, 1]
        valid = np.abs(self.det) > 1e-10
        den = np.where(valid, self.det, 1)
        u = (dx * self.v[:, 1] - dy * self.v[:, 0]) / den
        v = (self.u[:, 0] * dy - self.u[:, 1] * dx) / den
        inside = valid & (u >= -1e-07) & (v >= -1e-07) & (u + v <= 1 + 1e-07)
        if not inside.any():
            return np.array([x, y, -10.0])
        z = self.a[:, 2] + u * self.u[:, 2] + v * self.v[:, 2]
        return np.array([x, y, z[inside].max()])

    def path(self, points, step=0.006):
        out = []
        for a, b in zip(points, points[1:]):
            a, b = (np.array(a), np.array(b))
            n = max(2, int(np.linalg.norm(b - a) / step) + 1)
            out.extend((self.point(*p) for p in np.linspace(a, b, n, endpoint=False)))
        out.append(self.point(*points[-1]))
        return np.array(out)

def eyes(mood='sly', size=1100):
    im = Image.new('RGBA', (size, size))
    marks = []

    def p(x, y):
        return ((x + 0.5) * size, y * size)
    for s in (-1, 1):
        sh = -0.003 if s < 0 else 0.004
        lift = 0.013 if mood == 'surprise' else 0
        top = [(0.066, 0.451 + sh), (0.106, 0.425 + sh - lift), (0.149, 0.419 + sh - lift), (0.193, 0.43 + sh - lift), (0.237, 0.45 + sh)]
        bot = [(0.217, 0.474 + sh + lift * 0.55), (0.177, 0.488 + sh + lift), (0.134, 0.488 + sh + lift), (0.096, 0.475 + sh), (0.066, 0.451 + sh)]
        if mood == 'sly':
            top = [(.066,.451+sh),(.110,.437+sh),(.154,.426+sh),
                   (.204,.429+sh),(.239,.444+sh)]
            bot = [(.216,.474+sh),(.177,.488+sh),(.130,.483+sh),
                   (.093,.466+sh),(.066,.451+sh)]
        if mood == 'delight':
            top = [(.066,.450+sh),(.112,.434+sh),(.155,.429+sh),(.199,.433+sh),(.237,.446+sh)]
            bot = [(.213,.459+sh),(.166,.468+sh),(.120,.467+sh),(.066,.450+sh)]

        def mirror(pts):
            return [(s * x, y) for x, y in pts]
        ap = Image.new('L', im.size)
        ImageDraw.Draw(ap).polygon([p(*a) for a in mirror(top + bot)], fill=255)
        layer = Image.new('RGBA', im.size, (252, 241, 225, 255))
        d = ImageDraw.Draw(layer)

        def oval(x, y, rx, ry, c):
            d.ellipse([p(x - rx, y - ry), p(x + rx, y + ry)], fill=c)
        oval(s * 0.145, 0.454 + sh, 0.037, 0.04, (48, 108, 109, 255))
        oval(s * 0.145, 0.454 + sh, 0.029, 0.033, (87, 157, 155, 255))
        oval(s * 0.142, 0.452 + sh, 0.022, 0.026, (*LASH, 255))
        oval(s * 0.134, 0.436 + sh, 0.009, 0.01, (255, 250, 240, 255))
        layer.putalpha(ap)
        im.alpha_composite(layer)
        marks.append((mirror(top), LASH, 0.024))
        marks.append((mirror([top[-2], top[-1], (0.250, 0.433 + sh)]), LASH, 0.019))
        marks.append((mirror(bot[:-1]), (159, 111, 99), 0.006))
        if mood == 'surprise':
            b = [(0.072, 0.37), (0.128, 0.323), (0.19, 0.322), (0.239, 0.355)]
        elif mood == 'delight':
            b = [(0.072, 0.39), (0.132, 0.345), (0.185, 0.337), (0.236, 0.36)]
        else:
            b = [(.065,.383),(.124,.351),(.178,.346),(.238,.365)]
        if s < 0 and mood == 'sly':
            b = [(x, y-.010-.008*(x-.065)/.173) for x,y in b]
        marks.append((mirror(b), BROW, 0.030))
    if mood == 'delight':
        d = ImageDraw.Draw(im)
        shape = [(-.109,.695),(-.051,.718),(.018,.718),(.112,.681),(.091,.751),(.028,.788),(-.036,.774),(-.082,.746)]
        d.polygon([p(*a) for a in shape], fill=(92, 29, 44, 255))
        d.polygon([p(*a) for a in [(-.081,.711),(-.031,.730),(.032,.725),(.091,.697),(.075,.724),(.014,.748),(-.043,.741)]], fill=(250, 239, 220, 255))
        marks.append((shape + [shape[0]], LIP, .015))
    elif mood == 'surprise':
        d = ImageDraw.Draw(im)
        d.ellipse([p(-0.033, 0.701), p(0.039, 0.77)], fill=(107, 40, 47, 255))
    else:
        marks.append(([(-.087,.710),(-.040,.723),(.012,.727),(.060,.714),(.091,.704)], LIP, .022))
        marks.append(([(-.027,.745),(.010,.745),(.035,.738)], (190,125,115), .008))
    return (np.asarray(im), marks)

def render(meshes, yaw, *, size=550, bust=False, full=False, mood='sly', ss=2, stable_ink=True):
    scale, shift = full_projection(meshes) if full else ((.53,.038) if bust else (.91,.085))
    scaled = []
    for m, mat in meshes:
        v = m.vertices * scale
        v[:, 1] += shift
        scaled.append((Mesh(v, m.faces), mat))
    mask, n, world, mat, right, cam, sc = geo.raster(scaled, yaw, size=size, ss=ss)
    world[:, 1] -= shift
    world /= scale
    sc *= scale
    S = size * ss
    ox = S * 0.5
    oy = S * 0.055 + shift * S * 0.77
    light = right * 0.4 - np.array([0, 0.42, 0]) + cam * 0.81
    light /= np.linalg.norm(light)
    dot = n @ light
    colors = PAL[mat, np.digitize(dot, [-0.1, 0.41])].copy()
    colors[mat == 2] = [36, 27, 45]
    x, y, z = world.T
    skin = mat == 0
    X = x[skin]
    Y = y[skin]
    Z = z[skin]
    N = n[skin]
    ll = light.copy()
    ll[1] = 0
    ll /= np.linalg.norm(ll)
    score = X * ll[0] + Z * ll[2]
    bend = np.interp(Y, [0.22, 0.38, 0.48, 0.64, 0.8, 0.91], [0.0, -0.005, 0.02, -0.012, -0.004, -0.022])
    skincol = np.tile(PAL[0, 1], (len(X), 1))
    skincol[score < 0.08 + bend] = PAL[0, 0]
    skincol[score > 0.236 + bend] = PAL[0, 2]
    under = (Y > 0.57) & (Y < 0.68) & (Z > 0.34) & (np.abs(X) < 0.115) & (N[:, 1] > 0.73) & (Y > 0.615)
    if abs(cam[0]) > 0.5:
        skincol[under] = [222, 185, 165]
    colors[skin] = skincol
    H = mat == 1
    colors[H] = [165, 41, 52]
    colors[H & ((dot < -.20) | ((y > .34+.21*np.abs(x)) & (z < -.035)))] = [112,27,44]
    colors[H & (y < .225+.14*x) & (dot > .38)] = [195,55,60]
    for pts, width in [([(-.26,.35),(-.19,.25),(-.06,.165),(.10,.120),(.23,.075)],.011),
                       ([(-.18,.327),(-.075,.262),(.055,.211),(.20,.165)],.007)]:
        band = H & (np.abs(x) > 0.13) & (y < 0.46) & (geo.line_dist(z, y, pts) < width)
        colors[band] = [119, 29, 44]
    tail = H & (y > 0.57) & (z < -0.25)
    colors[tail & (x + .18*y < .06) & (dot < .33)] = [122,27,44]
    colors[tail & (dot > .40) & (geo.line_dist(z,y,[(-.37,.63),(-.435,.77),(-.478,.90),(-.48,1.02),(-.44,1.13)]) < .028)] = [191,47,57]
    tex, marks = eyes(mood)
    T = len(tex)
    yy = np.where(y > 0.48, 0.48 + (y - 0.48) / sculpt.SQUASH, y)
    ix = np.clip(((x + 0.5) * T).astype(int), 0, T - 1)
    iy = np.clip((yy * T).astype(int), 0, T - 1)
    t = tex[iy, ix]
    active = skin & (n[:, 2] > 0.07) & (z > 0.11) & (t[:, 3] > 0)
    colors[active] = t[active, :3]
    rgba = np.zeros((S, S, 4), np.uint8)
    rgba[mask, :3] = colors
    rgba[mask, 3] = 255
    sleeve_mask = np.zeros((S,S), np.uint8)
    sleeve_mask[mask] = (mat == 13).astype(np.uint8)*255
    edge = np.asarray(Image.fromarray(sleeve_mask).filter(
        ImageFilter.MaxFilter(2*max(1,round(.011*sc))+1))) > 0
    target = np.zeros((S,S), bool)
    target[mask] = np.isin(mat, (6,7,9,12))
    rgba[edge & target,:3] = INK
    # The fingers have the same glove palette, but their visible boundaries
    # keep adjacent digits legible. No heavy stroke across the palm roots.
    digit_ids = np.full((S,S),-1,np.int8)
    digit_ids[mask] = mat
    for digit in range(14,19):
        visible = digit_ids == digit
        if not visible.any():
            continue
        edge = np.asarray(Image.fromarray(visible.astype(np.uint8)*255).filter(
            ImageFilter.MaxFilter(2*max(1,round(.006*sc))+1))) > 0
        adjacent = (digit_ids >= 14) & (digit_ids != digit)
        rgba[edge & adjacent,:3] = INK
    body = Image.fromarray(rgba)
    if stable_ink:
        surf = Surface(meshes[0][0])
        depth = np.full((S, S), -np.inf)
        depth[mask] = world @ cam
        skinmask = np.zeros((S, S), bool)
        skinmask[mask] = skin
        s = -1 if yaw >= 0 else 1
        if abs(yaw) < 100:
            anchor = surf.point(s * 0.036, 0.637)
            apx = float(anchor @ right * sc + ox)
            apy = float(anchor[1] * sc + oy)
            ix0 = int(np.clip(round(apx), 0, S - 1))
            iy0 = int(np.clip(round(apy), 0, S - 1))
            if skinmask[iy0, ix0] and anchor @ cam >= depth[iy0, ix0] - 0.035:
                flip = 1 if yaw >= 0 else -1
                q = [(-.014,-.008),(-.003,.004),(.016,.004)]
                pts = [(apx + flip * a * sc, apy + b * sc) for a, b in q]
                layer = Image.new('RGBA', body.size)
                dr = ImageDraw.Draw(layer)
                dr.line(pts, fill=(*NOSE, 255), width=max(1, round(0.021 * sc)), joint='curve')
                aa = np.asarray(layer.getchannel('A')).copy()
                aa[~skinmask] = 0
                layer.putalpha(Image.fromarray(aa))
                body.alpha_composite(layer)
        for path, col, w in marks:
            p = surf.path(path)
            d = p @ cam
            px = p @ right * sc + ox
            py = p[:, 1] * sc + oy
            xi = np.clip(np.round(px).astype(int), 0, S - 1)
            yi = np.clip(np.round(py).astype(int), 0, S - 1)
            ok = (p[:, 2] > -1) & (px >= 0) & (px < S) & (py >= 0) & (py < S) & skinmask[yi, xi] & (d >= depth[yi, xi] - 0.025)
            layer = Image.new('RGBA', body.size)
            dr = ImageDraw.Draw(layer)
            width = max(1, round(w * sc))
            rad = width / 2
            runs = []
            run = []
            for a, b, vis in zip(px, py, ok):
                if vis:
                    run.append((float(a), float(b)))
                elif run:
                    runs.append(run)
                    run = []
            if run:
                runs.append(run)
            for run in runs:
                if len(run) < 2:
                    continue
                dr.line(run, fill=(*col, 255), width=width, joint='curve')
                for a, b in (run[0], run[-1]):
                    dr.ellipse((a - rad, b - rad, a + rad, b + rad), fill=(*col, 255))
            a = np.asarray(layer.getchannel('A')).copy()
            a[~skinmask] = 0
            layer.putalpha(Image.fromarray(a))
            body.alpha_composite(layer)
    outer = geo.joined_outline(body, max(1, round(0.033 * sc)), INK)
    return outer.resize((size, size), Image.Resampling.LANCZOS)
