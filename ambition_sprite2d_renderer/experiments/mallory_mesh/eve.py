"""Eve: second authoring experiment on the shared connected-mesh paint path.

The production Eve in crypto_crew is deliberately unchanged.  This is a
preview-only head and clothing study.  Book and satchel are static art props,
not runtime inventory or a proposed actor definition.
"""
from __future__ import annotations

import argparse
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from . import geometry as geo
from .body import full_projection, hand_meshes
from .head import SLY_CAGE
from .surface_ink import Surface, paint_marks
from .mallory import ring, limb, panel, trim, insignia

INK = (34,22,48)
LASH = (37,23,39)
BROW = (79,42,43)
LIP = (137,66,65)
SKIN_LINE = (166,104,90)
SKIN, HAIR, HOOD, HOOD_DARK, HOOD_LIGHT, CREAM, DRESS, DRESS_DARK, DRESS_LIGHT, LEATHER, GOLD, BOOT, PAPER, COVER, LOCK, SLEEVE, MANTLE, SOLE = range(18)
PAL = np.array([
    [[207,150,132],[246,199,171],[255,224,194]],  # skin
    [[64,35,39],[98,54,46],[139,82,62]],         # hair
    [[57,36,78],[103,52,118],[145,77,147]],      # hood
    [[40,24,57],[68,38,87],[97,53,112]],         # hood lining / shadow
    [[99,57,119],[166,102,166],[197,131,188]],   # purple trim
    [[180,143,136],[243,210,183],[255,234,210]], # underhood cloth
    [[75,39,92],[119,60,132],[153,83,155]],      # dress
    [[50,29,68],[80,42,96],[117,62,127]],        # dress shadow
    [[119,72,132],[192,130,184],[222,167,207]],  # hem/cuffs
    [[79,39,40],[132,71,58],[178,103,76]],       # satchel/strap
    [[145,90,35],[235,169,65],[255,219,124]],    # clasp/buckle
    [[38,24,38],[75,44,49],[113,70,67]],         # shoes
    [[170,135,108],[230,205,166],[255,235,195]], # page edges
    [[59,35,78],[91,49,106],[136,74,143]],       # book
    [[69,38,40],[104,58,48],[145,87,65]],        # face framing curls
    [[74,38,91],[119,60,132],[153,83,155]],      # sleeves
    [[59,32,82],[105,52,122],[151,80,153]],      # folded mantle
    [[30,21,34],[48,30,42],[74,44,49]],          # boot sole
],dtype=np.uint8)
# Rear curls are separate material groups so native rigs can keep their
# lower ends behind the anterior neck and mantle.
REAR_HAIR, REAR_LOCK = len(PAL), len(PAL)+1
PAL = np.concatenate([PAL, PAL[[HAIR,LOCK]]],axis=0)
def hair_paint(colors, world, normals, materials, light, dot):
    """Broad, low-contrast cel planes on the continuous brown hair masses.

    Keep a finite palette for native SVG regions; do not alter the face,
    hood or other materials. Intermediate tones soften hard normal bands.
    """
    for material in (HAIR, LOCK, REAR_HAIR, REAR_LOCK):
        mask = materials == material
        if not mask.any():
            continue
        dark, mid, bright = PAL[material].astype(float)
        tones = np.array([dark, .47*dark+.53*mid, mid,
                          .54*mid+.46*bright, bright]).round().astype(np.uint8)
        colors[mask] = tones[np.digitize(dot[mask], [-.45, -.10, .28, .69])]


MOODS = ('attentive','eager','concerned','determined','surprised','reassured')


def head_cage():
    """A broader, softer cheek and short jaw; nose in the same surface.

    Start from the existing closed cage topology, but alter the row widths,
    face length and nasal ridge together, not via independent relief bumps.
    The coordinate authoring landmarks below are Eve's own.
    """
    widths = [(0.085,1.01),(.30,1.04),(.455,1.055),(.555,1.08),
              (.65,1.10),(.735,1.105),(.84,1.095),(.955,1.04),(.985,.94)]
    ridge = { .505:(.292,.266,.229), .555:(.327,.310,.256),
             .585:(.356,.344,.288), .605:(.380,.367,.300),
             .615:(.383,.370,.301), .625:(.382,.369,.300),
             .635:(.370,.359,.294), .65:(.344,.334,.282),
             .665:(.312,.303,.270), .683:(.285,.279,.253)}
    ys = np.array([y for y,_ in SLY_CAGE])
    cage = np.array([h for _,h in SLY_CAGE])
    rows = []
    for y in sorted(set(ys)|set(ridge)):
        w = np.interp(y,*zip(*widths))
        half = []
        for k in range(cage.shape[1]):
            x,z = [np.interp(y,ys,cage[:,k,i]) for i in (0,1)]
            if y in ridge and k < 3:
                z = ridge[y][k]
            # A round chin rather than the pronounced angular Mallory jaw.
            if y > .735:
                z -= .017 * (y-.735)/.25 * max(0,1-k/4)
            half.append((x*w,z))
        # Shorter lower face. Surface marks are authored directly in this
        # finished coordinate system, rather than using a Mallory y warp.
        yy = .07 + .98*(y-.085) if y <= .455 else .4326 + .74*(y-.455)
        rows.append((yy,tuple(half)))
    return rows


def make_head():
    return geo.subdivide(geo.subdivide(geo.control_mesh(head_cage())))


def _mirror_ring(half):
    # Starts on the top centerline, through the right side, to bottom center.
    return np.asarray(list(half)+[(-x,y,z) for x,y,z in reversed(half[1:-1])],float)


def _strip(a,b):
    return geo.ring_mesh([np.asarray(a),np.asarray(b)],closed=False)


def hood_meshes():
    """Open, layered cloth hood, authored in three dimensions.

    The aperture surrounds the actual face; the shell joins the opening to
    a peaked back. There is no filled ellipse pasted over the head. The
    inner rim and pale upper lining are genuine surfaces, so they occlude
    correctly in profile and turn away with the hood.
    """
    aperture = _mirror_ring([
        (0,.204,.325),(.123,.207,.323),(.234,.255,.268),(.311,.342,.201),
        (.333,.455,.142),(.326,.568,.102),(.288,.690,.035),
        (.224,.785,-.065),(.120,.861,-.163),(0,.885,-.194)])
    lip = _mirror_ring([
        (0,.106,.345),(.157,.120,.340),(.285,.194,.296),(.374,.307,.226),
        (.398,.440,.154),(.393,.570,.115),(.347,.722,.053),
        (.274,.840,-.043),(.150,.928,-.146),(0,.950,-.184)])
    mid = _mirror_ring([
        (0,-.035,-.070),(.207,.001,-.057),(.350,.103,-.054),(.420,.260,-.073),
        (.428,.417,-.078),(.425,.557,-.088),(.386,.733,-.100),
        (.303,.882,-.080),(.147,.950,-.078),(0,.970,-.070)])
    back = _mirror_ring([
        (0,.040,-.291),(.172,.049,-.310),(.287,.130,-.360),(.348,.284,-.410),
        (.354,.422,-.426),(.339,.580,-.398),(.275,.730,-.344),
        (.204,.850,-.300),(.105,.894,-.255),(0,.912,-.246)])
    tip = back.copy()
    tip[:,0] *= .49
    tip[:,1] = .46 + (tip[:,1]-.46)*.59
    tip[:,2] -= .065
    # Draw the lower opening back toward the nape. The original ring
    # extended well below the chin and covered the separate neck bone.
    # Apply the same deformation to every ring before constructing its
    # turned facing, so shell and lining cannot separate at the new edge.
    for r in (aperture, lip, mid, back, tip):
        t = np.clip((r[:,1]-.64)/.33, 0., 1.)
        r[:,1] -= .197*t**1.25
        r[:,2] -= .072*t*np.clip((r[:,2]+.27)/.36,0.,1.)
    # Inward turn of the cloth edge prevents a paper-thin opening.
    turned = aperture.copy(); turned[:,2] -= .065
    shell = geo.ring_mesh([aperture,lip,mid,back,tip],closed=False)
    last = tuple(range(len(shell.vertices)-len(tip),len(shell.vertices)))
    shell = geo.Mesh(shell.vertices,shell.faces+(last,))
    out = [(shell,HOOD),(_strip(turned,aperture),HOOD_DARK)]
    # Wide shadowed facing along the front rim. A smaller pale cap/lining
    # occupies only the forehead arc rather than outlining the whole face.
    between = aperture*.66+lip*.34
    between[:,2] += .009
    inner = aperture.copy(); inner[:,2] += .007
    out.append((_strip(inner,between),HOOD_DARK))
    ids = list(range(len(aperture)-3,len(aperture)))+list(range(4))
    a,b = inner[ids].copy(),(aperture*.44+lip*.56)[ids].copy()
    a[:,2]+=.016;b[:,2]+=.016
    v=np.concatenate([a,b]); n=len(a)
    out.append((geo.Mesh(v,tuple((j,j+1,n+j+1,n+j) for j in range(n-1))),CREAM))
    return out


def smooth_lock_sections(points, radii, steps=3):
    """Sample rounded C1 curves through the authored curl landmarks.

    A bounded tangent at each knot avoids sharp turns and preserves the
    tips, while positive radii interpolate without overshooting the authored
    mass. Identical sampling for every hood stage keeps the swept topology.
    """
    p=np.asarray(points,float); r=np.asarray(radii,float)
    tangents=np.empty_like(p)
    tangents[0]=p[1]-p[0]; tangents[-1]=p[-1]-p[-2]
    for i in range(1,len(p)-1):
        a,b=p[i]-p[i-1],p[i+1]-p[i]
        tangent=(a+b)*.5
        limit=min(np.linalg.norm(a),np.linalg.norm(b))
        tangents[i]=tangent*min(1.,limit/max(1e-12,np.linalg.norm(tangent)))
    out=[]; widths=[]
    for i in range(len(p)-1):
        for j in range(steps):
            t=j/steps; t2=t*t; t3=t2*t
            out.append((2*t3-3*t2+1)*p[i]+(t3-2*t2+t)*tangents[i]
                       +(-2*t3+3*t2)*p[i+1]+(t3-t2)*tangents[i+1])
            widths.append(r[i]+(r[i+1]-r[i])*t)
    return np.asarray(out+[p[-1]]), np.asarray(widths+[r[-1]])


def swept_lock(points,radii):
    """Closed swept hair mass, flattened into the local face plane."""
    points, radii = smooth_lock_sections(points, radii)
    rings=[]; n=12
    for j,(p,(w,d)) in enumerate(zip(points,radii)):
        t=points[min(j+1,len(points)-1)]-points[max(0,j-1)]
        t/=max(1e-12,np.linalg.norm(t))
        u=np.array([-t[1],t[0],0.]); u/=max(1e-12,np.linalg.norm(u))
        v=np.cross(t,u); v/=np.linalg.norm(v)
        rings.append(np.asarray([p+w*u*math.cos(a)+d*v*math.sin(a)
                                 for a in np.arange(n)*math.tau/n]))
    return geo.subdivide(geo.ring_mesh(rings))


def curls():
    # Curled bangs leave the open eyes unobstructed. The hair is physical
    # brown sculptural masses, not a facial texture or angle-specific stamp.
    out=[]
    for s in (-1,1):
        if s < 0:
            path=[(-.006,.224,.292),(-.107,.229,.309),(-.215,.276,.293),
                  (-.300,.346,.230),(-.321,.419,.180),(-.301,.488,.208),
                  (-.309,.540,.210),(-.303,.591,.222),(-.249,.623,.270),
                  (-.230,.659,.267),(-.270,.692,.238)]
            radii=[(.025,.020),(.079,.036),(.090,.042),(.066,.047),
                   (.052,.041),(.041,.033),(.046,.041),(.051,.045),
                   (.042,.036),(.030,.027),(.008,.012)]
        else:
            path=[(.002,.224,.294),(.096,.245,.310),(.200,.286,.286),
                  (.290,.351,.230),(.318,.424,.177),(.301,.488,.203),
                  (.306,.539,.209),(.298,.590,.224),(.248,.622,.270),
                  (.230,.658,.267),(.269,.689,.240)]
            radii=[(.022,.019),(.063,.037),(.079,.042),(.067,.046),
                   (.050,.041),(.038,.033),(.047,.042),(.046,.042),
                   (.039,.034),(.030,.026),(.008,.012)]
        out.append((swept_lock(path,radii),HAIR))
        # A narrow overlapping sweep inside the crown. It shares depth with
        # the bangs, rather than being a hard outline floating on them.
        short=[(s*.033,.231,.303),(s*.113,.259,.334),(s*.207,.305,.313),(s*.260,.351,.268)]
        out.append((swept_lock(short,[(.015,.011),(.041,.021),(.041,.021),(.009,.012)]),LOCK))
    return out


def hair_crown():
    """A complete fitted hairstyle, not just the curls visible in the hood.

    The crown follows the same skull cage in both wardrobe states. Long
    side and rear hair are swept to a rounded nape, leaving the face and
    anterior neck clear. The existing asymmetric bangs sit over this mass.
    """
    rows = head_cage()
    ys = np.asarray([y for y,_ in rows])
    pts = np.asarray([list(h)+[(-x,z) for x,z in reversed(h[1:-1])] for _,h in rows])
    n=pts.shape[1]
    angles=np.arange(n)*math.tau/n
    # At the forehead the cap ends under the parted bangs; at the back it
    # descends to the nape. The asymmetric part is shared by both facings.
    edges=np.asarray([.232,.245,.282,.344,.454,.587,.692,.758,.783,
                      .765,.706,.595,.468,.351,.295,.252])
    rings=[]
    for t in (0.,.12,.29,.49,.69,.86,1.):
        ring=[]
        for k,a in enumerate(angles):
            y=.045+t*(edges[k]-.045)
            # Sample the cage at the height of the hair, with a broad
            # overhanging volume over the crown and taper at the edge.
            x,z=(np.interp(max(ys[0],y+.014),ys,pts[:,k,i]) for i in (0,1))
            off=.028+.029*math.sin(math.pi*t)**.7
            if t==0.:
                x*=.52;z*=.52
            else:
                x+=off*math.sin(a);z+=off*math.cos(a)
            ring.append((x,y,z))
        rings.append(np.asarray(ring))
    inner=rings[-1].copy();inner[:,0]*=.90;inner[:,2]*=.90;inner[:,1]-=.006
    return geo.subdivide(geo.ring_mesh(rings+[inner]))


def nape_locks(*, tucked=False):
    """Sculptural waves at the nape, tucked under the raised hood."""
    out=[]
    for s in (-1,1):
        path=[(s*.245,.375,-.160),(s*.288,.482,-.187),
              (s*.265,.604,-.220),(s*.216,.702,-.254),
              (s*.235,.756,-.260),(s*.175,.802,-.254)]
        radii=[(.048,.036),(.068,.061),(.065,.052),(.055,.042),(.048,.037),(.010,.012)]
        if tucked:
            path=[(x*(1.-.10*tucked),y-.046*tucked*max(0.,(y-.45)/.36),z*(1.-.07*tucked)) for x,y,z in path]
        out.append((swept_lock(path,radii),HAIR))
    # A broad swept back lock breaks the helmet-like crown into two
    # overlapping waves. Its warm highlight is a material, not a line.
    for path,radii in (
        ([(-.11,.126,-.235),(-.195,.205,-.307),(-.21,.326,-.359),
          (-.139,.455,-.354),(-.076,.561,-.317),(-.106,.678,-.270),(-.174,.751,-.219)],
         [(.016,.018),(.065,.028),(.092,.031),(.081,.034),(.075,.036),(.060,.035),(.015,.017)]),
        ([(.04,.132,-.252),(.12,.205,-.315),(.17,.324,-.356),
          (.124,.453,-.354),(.091,.557,-.322),(.137,.682,-.263),(.11,.774,-.195)],
         [(.014,.016),(.062,.026),(.082,.028),(.078,.034),(.066,.032),(.052,.030),(.012,.015)])):
        if tucked:
            path=[(x*(1.-.06*tucked),y-.035*tucked*max(0.,(y-.45)/.36),z*(1.-.09*tucked)) for x,y,z in path]
        out.append((swept_lock(path,radii),LOCK))
    return out


def raised_hood_scene():
    # Preserve face scale and clearance at the sides and back.
    out=[]
    for mesh,mat in hood_meshes():
        v=mesh.vertices.copy()
        back=np.clip((.14-v[:,2])/.55,0,1)
        v[:,0]*=1-.018*back
        v[:,2]-=.064*back**2
        v[:,2]+= .028*back**2*np.clip((v[:,1]-.48)/.36,0,1)
        out.append((geo.Mesh(v,mesh.faces),mat))
    return out


def long_locks(unfold=1.):
    """Long posterior waves; the same locks are gathered under a raised hood.

    Length and silhouette are authored in skull coordinates, and each curl
    is an actual swept volume. When the hood is lowered the tucked locks
    relax toward the shoulders, rather than replacing the entire hairstyle.
    """
    out=[]
    for side in (-1,1):
        for i in range(3):
            # Stagger roots and tips so the back reads as overlapping curls,
            # not a uniform row of tubes. Keep all roots inside the crown.
            x=.105+.080*i
            z=-.285+.035*i
            ys=np.array([.42,.55,.68,.80,.93,1.04,1.14,1.25,1.29])
            if i==0: ys+=np.linspace(0,.08,len(ys))
            if i==2: ys-=np.linspace(0,.13,len(ys))
            # Related but non-identical curls: vary phase, depth, amplitude
            # and terminal hook, rather than duplicating one corrugated lock.
            u=np.linspace(0.,1.,len(ys))
            phase=.55*i+.20*(side>0)
            envelope=np.sin(np.pi*u*.93)**.55
            wave=(.064+.006*i)*envelope*np.sin(3.1*np.pi*u+phase)
            wave+=.037*u**4*np.sin(5*np.pi*u+phase)
            rear=.045*envelope*np.sin(3.6*np.pi*u+phase+.7)
            ys+=.022*u**2*np.sin(phase+4*u)
            path=np.column_stack([side*(x+wave),ys,z-rear])
            # Coiled hair under the hood stays at the nape, behind the face.
            tucked=path.copy()
            tucked[:,0]*=.86
            tucked[:,1]=.42+(tucked[:,1]-.42)*.40
            tucked[:,2]*=.92
            path=tucked+(path-tucked)*unfold
            radii=[(.040,.035),(.076,.061),(.081,.059),(.067,.055),
                   (.067,.051),(.057,.043),(.047,.038),(.034,.029),(.006,.009)]
            radii=[(w*(.78+.22*unfold),d*(.80+.20*unfold)) for w,d in radii]
            out.append((swept_lock(path,radii),REAR_LOCK if i%2==0 else REAR_HAIR))
    return out


HOOD_STAGES=9


def deform_hood(vertices, progress):
    """One cloth transform shared by the rim grips and all material meshes."""
    t=float(progress)
    if not 0. <= t <= 1.:
        raise ValueError('hood progress must be in [0, 1]')
    v=np.asarray(vertices,dtype=float).copy()
    y=v[:,1]-.73; z=v[:,2]+.22
    angle=math.radians(110*t)
    c,s=math.cos(angle),math.sin(angle)
    gather=max(0.,(t-.23)/.77)
    v[:,0]*=1.-.22*gather
    v[:,1]=.73+(c*y-s*z)*(1.-.72*gather)+.20*gather
    v[:,2]=-.22+(s*y+c*z)*(1.-.65*gather)-.04*t
    return v


def hood_rim_grip(progress, side):
    """Anatomical side of the actual sewn front opening, near the temple."""
    if side not in ('left','right'):
        raise ValueError(side)
    rim=raised_hood_scene()[0][0].vertices
    point=(rim[3]+rim[4])*.5
    point[0]*=-1. if side=='right' else 1.
    return deform_hood(point[None,:],progress)[0]


def transition_scene(progress):
    """Depth-resolved intermediate hood shapes, up=0 and down=1."""
    if not 0. <= progress <= 1.:
        raise ValueError('hood progress must be in [0, 1]')
    t=float(progress)
    if t==0.: return head_scene('up')
    if t==1.: return head_scene('down')
    u=max(0.,min(1.,(t-.23)/.77))
    head=[(make_head(),SKIN),(hair_crown(),HAIR)]+nape_locks(tucked=1.-u*u*(3.-2.*u))+curls()+long_locks(u*u*(3-2*u))
    for mesh,mat in raised_hood_scene():
        head.append((geo.Mesh(deform_hood(mesh.vertices,t),mesh.faces),mat))
    return head


def head_scene(hood='up'):
    if hood not in ('up','down','none'):
        raise ValueError(f'unknown hood state {hood!r}')
    head=[(make_head(),SKIN),(hair_crown(),HAIR)]+nape_locks(tucked=hood=='up')+curls()
    if hood=='up':
        return head+raised_hood_scene()
    return head+long_locks()


def face(mood='attentive',size=1100):
    if mood not in MOODS:
        raise ValueError(f'unknown Eve mood {mood!r}')
    image=Image.new('RGBA',(size,size)); marks=[]
    def p(x,y): return ((x+.5)*size,y*size)
    def oval(d,x,y,rx,ry,c): d.ellipse([p(x-rx,y-ry),p(x+rx,y+ry)],fill=c)
    for s in (-1,1):
        def mirror(points): return [(s*(.95*x),y) for x,y in points]
        top=[(.067,.465),(.090,.430),(.134,.409),(.183,.413),(.225,.435),(.245,.468)]
        bot=[(.227,.495),(.192,.517),(.151,.523),(.104,.508),(.077,.487),(.067,.465)]
        if mood=='surprised':
            top=[(.064,.463),(.085,.414),(.133,.387),(.182,.389),(.231,.421),(.247,.468)]
            bot=[(.230,.508),(.189,.536),(.143,.537),(.103,.518),(.075,.490),(.064,.463)]
        elif mood=='concerned':
            top=[(.067,.455),(.102,.438),(.153,.438),(.205,.452),(.245,.473)]
            bot=[(.218,.501),(.172,.512),(.128,.508),(.084,.482),(.067,.455)]
        elif mood=='determined':
            top=[(.068,.473),(.106,.448),(.156,.430),(.204,.430),(.245,.447)]
            bot=[(.223,.490),(.183,.512),(.141,.515),(.094,.498),(.068,.473)]
        elif mood=='reassured':
            marks.append((mirror([(.070,.473),(.105,.445),(.154,.439),(.206,.450),(.244,.477)]),LASH,.023))
            marks.append((mirror([(.215,.455),(.244,.477),(.251,.463)]),LASH,.020))
        if mood!='reassured':
            ap=Image.new('L',image.size)
            ImageDraw.Draw(ap).polygon([p(*q) for q in mirror(top+bot)],fill=255)
            layer=Image.new('RGBA',image.size,(255,245,228,255));d=ImageDraw.Draw(layer)
            cx=s*.145 + .008; cy=.460 if mood!='surprised' else .457
            oval(d,cx,cy,.042,.052,(31,72,130,255))
            oval(d,cx,cy+.005,.034,.043,(48,135,199,255))
            oval(d,cx,cy-.004,.024,.036,(25,29,57,255))
            oval(d,cx-.013,cy-.022,.012,.015,(255,250,237,255))
            oval(d,cx+.016,cy+.025,.006,.007,(163,222,243,255))
            layer.putalpha(ap); image.alpha_composite(layer)
            marks.append((mirror(top),LASH,.023))
            marks.append((mirror([top[-2],top[-1],(.253,top[-1][1]-.020)]),LASH,.020))
            marks.append((mirror(bot[:-1]),(151,93,84),.007))
        if mood=='concerned':
            brow=[(.068,.380),(.114,.350),(.165,.367),(.215,.389)]
        elif mood=='determined':
            brow=[(.069,.413),(.121,.386),(.173,.368),(.226,.377)]
        elif mood=='surprised':
            brow=[(.069,.350),(.118,.315),(.174,.317),(.228,.346)]
        else:
            brow=[(.073,.367),(.121,.344),(.175,.347),(.224,.373)]
        marks.append((mirror(brow),BROW,.024))
    # A single compact nostril and soft lip marks. These strokes use the
    # same view-independent ink path as the eyes.
    marks.append(([(-.035,.554),(-.022,.566),(.000,.567)],SKIN_LINE,.014))
    if mood=='surprised':
        d=ImageDraw.Draw(image);oval(d,.005,.677,.035,.046,(99,38,45,255))
        oval(d,.009,.696,.025,.012,(190,93,96,255))
    elif mood in ('eager','reassured'):
        d=ImageDraw.Draw(image)
        shape=[(-.077,.652),(-.035,.671),(.016,.670),(.078,.647),(.057,.705),(.015,.731),(-.036,.714)]
        d.polygon([p(*q) for q in shape],fill=(106,38,49,255))
        d.polygon([p(*q) for q in [(-.060,.662),(-.023,.678),(.028,.675),(.062,.659),(.048,.682),(-.039,.688)]],fill=(255,239,217,255))
        marks.append((shape+[shape[0]],LIP,.012))
    elif mood=='concerned':
        marks.append(([(-.051,.688),(-.015,.672),(.021,.670),(.057,.682)],LIP,.017))
    elif mood=='determined':
        marks.append(([(-.060,.677),(-.015,.681),(.028,.678),(.065,.664)],LIP,.018))
    else:
        marks.append(([(-.059,.675),(-.023,.688),(.020,.687),(.062,.668)],LIP,.017))
        marks.append(([(-.020,.702),(.017,.700)],(203,125,112),.008))
    # The small beauty mark on her left cheek is consistent in world space.
    d=ImageDraw.Draw(image);oval(d,-.183,.556,.010,.011,(76,42,43,255))
    # Only the mouth region is translated upwards to match the shorter
    # lower face. Eye apertures retain their authored coordinates.
    shift = round(.023*size)
    cut = round(.635*size)
    mouth = image.crop((0,cut,size,size))
    image.paste((0,0,0,0),(0,cut,size,size))
    image.alpha_composite(mouth,(0,cut-shift))
    marks = [([(x,y-.023 if y>.635 else y) for x,y in pts],c,w) for pts,c,w in marks]
    return np.asarray(image),marks


def _cape():
    """A shoulder mantle with a joined neck, sweeping folds, and clasp."""
    out=[]
    from ...chargen.mantle import drape_point
    n=37
    # A genuine outer cape: shoulder extent includes the upper sleeve and
    # its cloth ease, not just the naked torso's radius.
    fit=dict(neck_y=.855,hem_y=1.305,collar_x=.17,collar_z=.16,
             shoulder_x=.576,shoulder_z=.368,back_drop=.075,z0=-.008)
    for s in (-1,1):
        rows=[]
        for t in (0.,.20,.40,.60,.80,1.):
            rows.append(np.array([drape_point(s*a,t,**fit)
                                  for a in np.linspace(.025,math.pi,n)]))
        v=np.concatenate(rows)
        shell=geo.Mesh(v,tuple((j*n+k,j*n+k+1,(j+1)*n+k+1,(j+1)*n+k)
                               for j in range(len(rows)-1) for k in range(n-1)))
        out.append((shell,MANTLE))
        # Folded hem facing: a band on the same surface, not an unattached
        # curve. Outer edge ends at the same points as the cloth.
        a=rows[-1].copy();b=a*.73+rows[-2]*.27
        # tiny outward offsets avoid a z-fighting coplanar duplicate
        for row in (a,b): row[:,0]*=1.008;row[:,2]*=1.009
        v=np.concatenate([a,b]);out.append((geo.Mesh(v,tuple((j,j+1,n+j+1,n+j) for j in range(n-1))),HOOD_DARK))
        # Fold crests run around the shoulders rather than down a cone.
        # Sample along the existing cloth rows and loft interpolated bands.
        for level in (.30,.57,.80):
            # Gather the folds toward the brooch, fanning out around
            # each shoulder; every point remains on the same drape.
            p=[]
            for k in range(1,n-1):
                a=math.pi*k/(n-1)
                t=level+(.82-level)*math.exp(-3.0*a)
                u=t*(len(rows)-1);j=min(len(rows)-2,int(u));f=u-j
                q=rows[j][k]*(1-f)+rows[j+1][k]*f
                q=q.copy();q[0]*=1.022;q[2]*=1.025;q[1]-=.010
                p.append(q)
            trim(p,HOOD_DARK,out,.013)
    center=np.array(drape_point(0.,.73,**fit)); center[2]+=.022
    out.append((geo.ellipsoid(center,(.063,.063,.025),n=20,lat=10),GOLD))
    return out


def body_scene(full=True,book=True):
    """Provisional fuller, shorter adult proportions and a layered dress."""
    out=[]
    out.append((ring([(0,.72,.045,.106,.099),(0,.89,.015,.110,.101),(0,.99,.015,.134,.13)]),SKIN))
    # Shoulder, bust, waist, hip. Width and depth are deliberate; the user
    # wants a different build, not Mallory with a purple coat.
    torso=[(0,.944,.000,.160,.146),(0,1.04,.008,.320,.186),(0,1.16,.028,.402,.258),
           (0,1.30,.037,.380,.287),(0,1.48,.021,.281,.214),(0,1.62,.006,.299,.224),
           (0,1.78,-.007,.427,.286),(0,1.97,-.010,.465,.296)]
    out.append((geo.subdivide(ring(torso,n=24)),DRESS))
    if full:
        # The skirt is a single flared drape; its border is a material band
        # following the same cloth rather than a floating ellipse.
        rows=[(1.54,.310,.224,0.),(1.76,.419,.284,-.005),(2.02,.459,.304,-.018),
              (2.32,.509,.323,-.025),(2.62,.549,.345,-.031),(2.69,.552,.348,-.031),(2.75,.548,.347,-.031)]
        nr=32; rings=[]
        for y,rx,rz,z in rows:
            ringpts=[]
            for a in np.arange(nr)*math.tau/nr:
                f=1+.028*math.cos(6*a)*min(1,(y-1.54)/.8)
                ringpts.append((rx*f*math.sin(a),y+.016*math.cos(3*a)*min(1,(y-1.54)/1.2),z+rz*f*math.cos(a)))
            rings.append(np.array(ringpts))
        for j in range(len(rows)-1):
            out.append((_strip(rings[j],rings[j+1]),DRESS_LIGHT if j==4 else DRESS))
        # Skirt panels and seam ink follow its actual frontward drape.
        for k in (0,5,27):
            p=[r[k].copy() for r in rings[1:5]]
            for q in p:q[0]*=1.008;q[2]*=1.013
            trim(p,DRESS_DARK,out,.009)
        for s in (-1,1):
            x=s*.177
            out.append((ring([(x,2.56,.001,.116,.115),(x,2.78,.012,.124,.128),
                              (x,2.93,.043,.131,.163),(x,2.985,.063,.151,.183)]),BOOT))
            out.append((geo.ellipsoid((x,2.969,.114),(.150,.082,.190),n=20,lat=10),BOOT))
            out.append((ring([(x,3.012,.102,.146,.190),(x,3.048,.102,.145,.190)],n=24),SOLE))
    # Leather belt follows waist; rectangular buckle, in place of the old
    # generic round dot. Note the asymmetrical bag on one side.
    out.append((ring([(0,1.491,.015,.323,.240),(0,1.583,.015,.333,.243)],n=32),LEATHER))
    buckle=[(-.060,1.493,.265),(.060,1.493,.265),(.060,1.582,.265),(-.060,1.582,.265),(-.060,1.493,.265)]
    trim(buckle,GOLD,out,.013)
    # Sleeves and simple hands (posed only). Arms taper toward the wrist.
    for s in (-1,1):
        if s<0 and book:
            path=[(-.292,1.098,-.015),(-.357,1.216,.025),(-.378,1.392,.058),(-.309,1.514,.212),(-.211,1.482,.338)]
        else:
            path=[(s*.292,1.102,-.010),(s*.361,1.236,.028),(s*.384,1.420,.056),(s*.344,1.566,.090),(s*.281,1.686,.146)]
        limb(path,[(.108,.118),(.115,.125),(.100,.108),(.084,.092),(.071,.080)],SLEEVE,out)
        a,b=np.array(path[-2]),np.array(path[-1]); v=b-a;v/=np.linalg.norm(v)
        limb([b-.073*v,b-.004*v],[(.091,.097),(.087,.092)],DRESS_LIGHT,out)
        center=b+.042*v
        if s<0 and book:
            # Palm wraps round the spine. Three small bent fingers are
            # visible at the lower corner, with rounded tips.
            out.append((geo.ellipsoid((-.231,1.495,.369),(.064,.066,.042),n=20,lat=10),SKIN))
            for i in range(3):
                yy=1.466+.022*i
                limb([(-.236,yy,.376),(-.206,yy-.007,.394),(-.183,yy-.003,.394)],
                     [(.014,.014),(.014,.014),(.009,.009)],SKIN,out,n=10)
        else:
            out.extend(hand_meshes(b+.010*v,(s*-.08,1.,.14),(0.,-.18,.98),s,SKIN,
                                   curl=.18,spread=.04))
    # A broad strap across the front, from shoulder to bag. It is partially
    # covered by the shoulder mantle and the posed arm, like real clothing.
    trim([(.22,1.088,.169),(.18,1.21,.233),(.04,1.43,.235),(-.14,1.64,.248),(-.33,1.84,.19)],LEATHER,out,.030)
    if full:
        # Side satchel has a sewn flap and a square buckle, distinct from
        # the held book. This mesh is a preview accessory only.
        bag=geo.subdivide(ring([(-.405,1.73,.078,.114,.092),(-.445,1.80,.089,.148,.105),
                                (-.452,2.05,.089,.145,.102),(-.438,2.12,.089,.119,.084)],n=12))
        out.append((bag,LEATHER))
        flap=[(-.554,1.790,.176),(-.326,1.78,.178),(-.315,1.933,.186),(-.450,1.970,.199),(-.565,1.933,.180)]
        panel(flap,LEATHER,out);trim(flap[1:]+[flap[0]],BOOT,out,.010)
        trim([(-.479,1.847,.202),(-.416,1.847,.202),(-.416,1.922,.202),(-.479,1.922,.202),(-.479,1.847,.202)],GOLD,out,.012)
    out.extend(_cape())
    if book:
        # Book centered near the left arm, its actual front face and pages
        # share an object-space transform. Use the existing GA seal, not the
        # concept sheet's star, if the book bears an emblem.
        q=np.array([(-.215,1.203,.300),(.047,1.222,.337),(.018,1.544,.359),(-.244,1.525,.322)])
        vv=np.concatenate([q,q+[0,0,.050]])
        out.append((geo.Mesh(vv,((0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0))),PAPER))
        panel(vv[4:]+[0,0,.004],COVER,out)
        trim([vv[i]+[0,0,.009] for i in (4,5,6,7,4)],GOLD,out,.009)
        u=vv[5]-vv[4];u/=np.linalg.norm(u);v=vv[7]-vv[4];v-=u*(v@u);v/=np.linalg.norm(v)
        cen=vv[4:].mean(axis=0)+[0,0,.012]
        # The existing insignia helper emits material 3 in Mallory's palette;
        # map it to Eve's gold material instead of assigning a new logo.
        seal=[];insignia(seal,cen,u,v,.065);out.extend((m,GOLD) for m,_ in seal)
    # Keep her head at the shared world scale, with a longer torso and
    # skirt/leg interval.  Apply one continuous transform to every piece,
    # including props and sleeves, so attachments stay registered.
    scaled=[]
    for mesh,mat in out:
        v=mesh.vertices.copy()
        y=v[:,1].copy()
        v[:,1] = y + .12*np.clip(y-1.0,0,.60) + .22*np.maximum(y-1.60,0)
        scaled.append((geo.Mesh(v,mesh.faces),mat))
    out=scaled
    return out


def render(meshes,yaw,*,mode='head',mood='attentive',size=550,ss=2):
    factor,shift=full_projection(meshes) if mode=='full' else {'head':(.98,.060),'bust':(.67,.055)}[mode]
    scaled=[]
    for mesh,mat in meshes:
        v=mesh.vertices*factor;v[:,1]+=shift
        scaled.append((geo.Mesh(v,mesh.faces),mat))
    mask,n,world,mat,right,cam,sc=geo.raster(scaled,yaw,size=size,ss=ss)
    world[:,1]-=shift;world/=factor;sc*=factor
    S=size*ss;origin=(S*.5,S*.055+shift*S*.77)
    light=right*.45-np.array([0,.45,0])+cam*.78;light/=np.linalg.norm(light)
    dot=n@light
    colors=PAL[mat,np.digitize(dot,[-.09,.43])].copy()
    hair_paint(colors,world,n,mat,light,dot)
    x,y,z=world.T
    # Broad graphic skin shading. Do not exaggerate cheek normals into
    # isolated protrusions or realistic patches. The nose's geometry is
    # already responsible for its contour.
    skin=mat==SKIN
    broad=np.column_stack((x/.35,(y-.48)/.72,(z+.045)/.36));broad/=np.maximum(np.linalg.norm(broad,axis=1,keepdims=True),1e-10)
    score=broad@light
    colors[skin]=PAL[SKIN,np.digitize(score[skin],[-.08,.43])]
    # Keep hood shading in broad planes; the angular shell supplies the
    # silhouette. A soft directional band follows the folded opening.
    hood=mat==HOOD
    colors[hood & (z<-.23) & (dot<.35)]=PAL[HOOD,0]
    colors[hood & (dot>.48) & (y<.58)]=PAL[HOOD,2]
    mantle=mat==MANTLE
    md=np.column_stack((x/.44,-np.full(len(x),.30),z/.29))
    md/=np.maximum(np.linalg.norm(md,axis=1,keepdims=True),1e-10)
    colors[mantle]=PAL[MANTLE,np.digitize((md@light)[mantle],[-.1,.48])]
    tex,marks=face(mood);T=len(tex)
    ix=np.clip(((x+.5)*T).astype(int),0,T-1);iy=np.clip((y*T).astype(int),0,T-1)
    t=tex[iy,ix]
    head_skin=skin&(y<.91)&(n[:,2]>.04)&(z>.10)
    active=head_skin&(t[:,3]>0);colors[active]=t[active,:3]
    rgba=np.zeros((S,S,4),np.uint8);rgba[mask,:3]=colors;rgba[mask,3]=255
    # A selective interior ink contour follows the actual visible curls.
    # Its thickness is much smaller than the joined outer silhouette.
    hair_mask=np.zeros((S,S),np.uint8);hair_mask[mask]=np.isin(mat,(HAIR,LOCK,REAR_HAIR,REAR_LOCK)).astype(np.uint8)*255
    hair_image=Image.fromarray(hair_mask)
    radius=max(1,round(.012*sc))
    edge=np.asarray(hair_image.filter(ImageFilter.MaxFilter(2*radius+1)))>0
    target=np.zeros((S,S),bool);target[mask]=np.isin(mat,(SKIN,HOOD,HOOD_DARK,CREAM)) & (y<.85)
    rgba[edge & target,:3]=INK
    sleeves=np.zeros((S,S),np.uint8);sleeves[mask]=(mat==SLEEVE).astype(np.uint8)*255
    sleeve_edge=np.asarray(Image.fromarray(sleeves).filter(ImageFilter.MaxFilter(2*max(1,round(.016*sc))+1)))>0
    target=np.zeros((S,S),bool);target[mask]=np.isin(mat,(DRESS,DRESS_DARK,LEATHER))
    rgba[sleeve_edge & target,:3]=INK
    body=Image.fromarray(rgba)
    depth=np.full((S,S),-np.inf);depth[mask]=world@cam
    skinmask=np.zeros((S,S),bool);skinmask[mask]=skin&(y<.91)
    paint_marks(body,Surface(meshes[0][0]),marks,depth=depth,skinmask=skinmask,
                right=right,cam=cam,scale=sc,origin=origin)
    result=geo.joined_outline(body,max(1,round(.032*sc)),INK)
    return result.resize((size,size),Image.Resampling.LANCZOS)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    parser.add_argument('--mode',choices=('head','bust','full'),default='full')
    parser.add_argument('--angles',nargs='+',type=int,default=[0,45,90,135,180,-45])
    parser.add_argument('--mood',choices=MOODS,default='attentive')
    parser.add_argument('--size',type=int,default=650)
    parser.add_argument('--supersample',type=int,default=2)
    parser.add_argument('--no-book',action='store_true')
    args=parser.parse_args(argv)
    if args.size<32 or args.supersample<1:
        parser.error('size must be at least 32 and supersample at least 1')
    meshes=head_scene()
    if args.mode!='head': meshes+=body_scene(full=args.mode=='full',book=not args.no_book)
    args.output.mkdir(parents=True,exist_ok=True)
    for a in args.angles:
        render(meshes,a,mode=args.mode,mood=args.mood,size=args.size,ss=args.supersample).save(args.output/f'{a:03d}.png')
        print(f'rendered Eve {args.mode} {a}',flush=True)


if __name__=='__main__': main()
