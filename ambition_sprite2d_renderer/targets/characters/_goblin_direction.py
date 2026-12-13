"""Authored horizontal projections for the shared goblin rig.

Yaw is expressed relative to a right-facing profile: 0 = profile,
.5 = front three-quarter, 1 = front, -.5 = rear three-quarter.
Each principal chest and head is drawn in its own local frame. Intermediate
chests interpolate their silhouette; fixed chest-local anatomical sockets
and painted surface panels rotate in one shared orthographic projection.
This is a 2.5D authoring model, not a runtime 3D mesh.
"""
from __future__ import annotations

import math

from ...authoring.rig import lerp_tuple

from . import _goblin_look as L


def chest_yaw(twist, yaw=0.):
    value = yaw if yaw else -.5 * twist
    return max(-.5, min(1., value))


def head_yaw(yaw):
    return round(2 * max(0., min(1., yaw))) / 2


# Each outline is a closed anatomical contour, from the near shoulder,
# over the collar and far shoulder, to the lower rib cage and belt. These
# are four different projections, not a horizontal scale of one contour.
# The silhouette is hand-tuned; sockets and surface panels are projected
# from their own persistent material coordinates below.
_CHESTS = {
    -.5: dict(outline=[(-12,-7),(-8,-12),(0,-13),(9,-11),(13,-6),
                         (12,2),(9,10),(1,11),(-8,10),(-13,3)]),
    0.: dict(outline=[(-10,-7),(-6,-11),(1,-12),(7,-10),(11,-5),
                        (12,2),(8,10),(0,11),(-8,9),(-11,2)]),
    .5: dict(outline=[(-14,-7),(-10,-11),(-1,-12),(8,-11),(13,-6),
                        (13,2),(10,10),(1,12),(-9,10),(-13,3)]),
    1.: dict(outline=[(-15,-7),(-11,-11),(0,-12),(11,-11),(15,-7),
                       (14,2),(10,10),(0,11.5),(-10,10),(-14,2)]),
}

# Barrel shoulders are broader and taller. Pot bellies remain low and full.
# These dimensions vary the new anatomical landmarks, not finished images.
_BODY = {'round':(1.,1.,0.), 'lean':(1.02,1.0,-.35),
         'pot':(1.07,.96,2.0), 'barrel':(1.37,1.30,1.1)}


# Chest-local 3D landmarks: (forward, lateral toward the near camera, down).
# They are not animation channels. The slight profile asymmetry is retained
# from the authored goblin rest pose. A single rigid rotation determines
# the horizontal projection of both roots, even between authored views.
_CHEST_SOCKETS = {
    'near': (-1., 12.0, -7.8),
    'far': (3.5, -12.0, -7.8),
    'neck': (5., 0., -9.5),
}


def project_chest_point(point, yaw, w=1., h=1.):
    """Project a fixed chest-local point; yaw=1 is a front view."""
    forward, lateral, down = point
    angle = math.pi * .5 * yaw
    return (w * (forward * math.cos(angle) - lateral * math.sin(angle)),
            h * down)


def chest_geometry(look, yaw):
    """Shared silhouette, projected FK sockets, and surface orientation."""
    yaw = chest_yaw(0., yaw)
    keys=sorted(_CHESTS)
    lo=max(k for k in keys if k<=yaw); hi=min(k for k in keys if k>=yaw)
    u=(yaw-lo)/(hi-lo) if hi!=lo else 0.
    a,b=_CHESTS[lo],_CHESTS[hi]
    w,h,belly=_BODY[look['torso']]
    belly_weight = min(1., 2. * (1. - yaw))
    def pt(p):
        x,y=p
        return (x*w + belly*belly_weight*max(0.,y)/12, y*h)
    outline=[pt(lerp_tuple(p,q,u)) for p,q in zip(a['outline'],b['outline'])]
    sockets={name:project_chest_point(point,yaw,w,h)
             for name,point in _CHEST_SOCKETS.items()}
    if look['torso']=='barrel':
        for side in ('near','far'):
            x,y=sockets[side]; sockets[side]=(x,y-.5)
    # The front of the belt and shirt is a material point on the chest.
    # Its view-facing visibility is separate from its projected x position.
    angle=math.pi*.5*yaw
    return dict(outline=outline, **sockets,
                seam=8.5*w*math.cos(angle), belt=7.5*w*math.cos(angle),
                neck_shift=sockets['neck'][0] - w * _CHEST_SOCKETS['neck'][0],
                w=w,h=h,yaw=yaw,angle=angle)


def shoulder_clearance(g, side):
    """Signed distance from a socket to the painted (smoothed) chest edge."""
    x,y=g[side]; poly=L.smooth(g['outline']); inside=False; distance=math.inf
    for (ax,ay),(bx,by) in zip(poly,poly[1:]+poly[:1]):
        dx,dy=bx-ax,by-ay
        if (ay>y)!=(by>y) and x<ax+dx*(y-ay)/dy:
            inside=not inside
        d2=dx*dx+dy*dy
        t=max(0.,min(1.,((x-ax)*dx+(y-ay)*dy)/d2)) if d2 else 0.
        distance=min(distance,math.hypot(x-ax-t*dx,y-ay-t*dy))
    return distance if inside else -distance


def _surface_span(g, y):
    """Horizontal bounds of the authored chest silhouette at design y."""
    outline=g['outline']; y*=g['h']; xs=[]
    for (ax,ay),(bx,by) in zip(outline,outline[1:]+outline[:1]):
        if min(ay,by)<=y<=max(ay,by) and ay!=by:
            xs.append(ax+(bx-ax)*(y-ay)/(by-ay))
    if not xs:
        # Surface panels only sample the rib cage, not the extended garment.
        return (0.,0.)
    return min(xs),max(xs)


def _surface_center(g):
    # For an elliptical cross section, the visible material hemisphere is
    # centred at atan2(width*sin(yaw), depth*cos(yaw)).
    a=g['angle']
    return math.atan2(12.*math.sin(a),10.*math.cos(a))


def _surface_point(g, phi, y):
    """Material longitude: 0 near flank, pi/2 sternum, -pi/2 spine.

    Scale the projected ellipse to the hand-authored outline at this height.
    This retains its character-specific silhouette while material features
    move around the rib cage instead of sliding on a static flat image.
    """
    left,right=_surface_span(g,y)
    return ((left+right)*.5 + (right-left)*.5*math.sin(phi-_surface_center(g)),
            y*g['h'])


def _clip_longitude(poly, boundary, keep_greater):
    """Clip one polygon in material space, before projection (no backface bleed)."""
    if not poly:return []
    inside=lambda v: v[0]>=boundary if keep_greater else v[0]<=boundary
    out=[]
    for a,b in zip(poly[-1:]+poly[:-1],poly):
        ia,ib=inside(a),inside(b)
        if ia!=ib:
            t=(boundary-a[0])/(b[0]-a[0])
            out.append((boundary,a[1]+t*(b[1]-a[1])))
        if ib:out.append(b)
    return out


def _surface_polygon(g, points):
    """Visible projected portion of a material polygon (longitude in degrees)."""
    center=_surface_center(g)
    poly=[(math.radians(phi),y) for phi,y in points]
    poly=_clip_longitude(poly,center-math.pi*.5,True)
    poly=_clip_longitude(poly,center+math.pi*.5,False)
    if len(poly)<3:return []
    # Sample curved projected edges, not straight chords across the ellipse.
    out=[]
    for a,b in zip(poly,poly[1:]+poly[:1]):
        n=max(1,math.ceil(abs(b[0]-a[0])/.18),math.ceil(abs(b[1]-a[1])/2.))
        out.extend(_surface_point(g,*lerp_tuple(a,b,i/n)) for i in range(n))
    return out


def swap_chest_depth(chest):
    """Put the same shoulder sockets on the opposite camera planes."""
    return dict(chest, near=chest['far'], far=chest['near'])


def torso(painter, S, yaw, *, opposite=False, swapped_depth=False):
    yaw=chest_yaw(0.,yaw)

    def paint(p):
        chest = chest_geometry(painter.L, yaw)
        if swapped_depth:
            chest = swap_chest_depth(chest)
        _paint_torso(p, painter, chest, opposite=opposite)

    return L.piece(painter.key('directional_torso',yaw,opposite,swapped_depth), 35,S,paint)


def _paint_torso(p, painter, g, *, opposite=False):
    pal, ink, look=painter.pal,painter.pal['ink'],painter.L
    w,h,yaw=g['w'],g['h'],g['yaw']
    t=g['outline']; seam=g['seam']; belt=g['belt']; outfit=look['outfit']
    back=yaw<-.24
    def plane(points,col,clip=t):p.inner(points,col,clip=clip)
    def stroke(points,col,weight=.65):p.line(points,col,weight)
    skin,sh,lt=pal['skin'],pal['skin_sh'],pal['skin_lt']
    cloth,cs,cl=pal['cloth'],pal['cloth_sh'],pal['cloth_lt']
    shirt=outfit in ('tunic','host','bard')
    fill=cloth if outfit=='tunic' else pal['shirt'] if shirt else skin
    shade=cs if outfit=='tunic' else pal['shirt_sh'] if shirt else sh
    light=cl if outfit=='tunic' else L.blend(fill,pal['bone'],.18) if shirt else lt
    p.shape(t,fill,ink,L.OW,shade=shade,light=light,d=(1.8,2.1))
    # Anatomical planes are material-space polygons, clipped to the visible
    # half of the chest and projected on every yaw. At profile, the near
    # flank is broad. As it turns, the pecs or back roll into view; no hard
    # profile/quarter switch at an arbitrary yaw threshold.
    nx,ny=g['neck']
    def surface(points,col):
        projected=_surface_polygon(g,points)
        if projected:plane(projected,col)
    # Scapula, near flank, near pec, far pec and belly are distinct material
    # regions, not different colors assigned to an invariant screen patch.
    surface([(-145,-7),(-108,-10),(-60,-8),(-32,-5),(-57,-.5),(-112,1),(-150,-2)],
            L.blend(fill,shade,.43))
    surface([(-42,-7),(-18,-10),(24,-9),(48,-5),(32,-1),(-18,1),(-45,-2)],
            L.blend(fill,light,.37))
    for lo,hi in ((32,87),(93,148)):
        surface([(lo,-7),(lo+14,-10),(hi-8,-8.5),(hi,-5),
                 (hi-5,-1.8),(lo+15,-.5),(lo,-3)],L.blend(fill,light,.43))
        surface([(lo+5,-2),(lo+15,-.5),(hi-5,-1.8),(hi-8,-.7),
                 (lo+14,1),(lo+4,-.9)],L.blend(fill,shade,.68))
    if not shirt:
        surface([(42,.3),(73,-1),(111,-.4),(139,2),(125,7.8),
                 (62,8.5),(42,4.5)],L.blend(skin,pal['belly'],.66))
        surface([(-127,1),(-89,2),(-53,1),(-42,5),(-73,8.5),(-114,8)],
                L.blend(fill,shade,.19))
    # The attachment footprint lives at the actual projected near-arm FK
    # socket. A tapered deltoid plane helps it read as one continuous body.
    sx,sy=g['near']; span=max(.25,math.cos(g['angle']))*w
    plane([(sx-3.6*span,sy-1.1*h),(sx-1.9*span,sy-2.5*h),
           (sx+1.6*span,sy-2.0*h),(sx+3.5*span,sy+.9*h),
           (sx+.7*span,sy+3.5*h),(sx-2.6*span,sy+2.2*h)],
          L.blend(fill,light,.29))
    # Sternum/spine creases emerge gradually from the tangent rather than
    # snapping into a different drawing. Their contrast follows visibility.
    center=_surface_center(g)
    for phi in (-math.pi/2,math.pi/2):
        visibility=math.cos(phi-center)
        if visibility>0.01:
            stroke([_surface_point(g,phi,y) for y in (-7,-4,-1,2)],
                   L.blend(fill,shade,.74*min(1.,visibility*2.)),.65)
    # Neck opening is actually centered on the painted collar rather
    # than sliding sideways on the tunic as the chest turns.
    if outfit=='tunic':
        if not back:
            p.inner([(nx-4.1*w,ny-.3),(nx+3.9*w,ny-.3),(nx+1.1*w,ny+4.4*h),
                     (nx-.8*w,ny+4.3*h)],skin,clip=t)
            stroke([(nx-4*w,ny+.3),(nx,ny+4*h),(nx+4*w,ny+.3)],cs,.9)
        else:stroke([(nx-4*w,ny+.3),(nx,ny+1.8),(nx+4*w,ny+.3)],cs,.8)
    elif outfit in ('host','bard') and not back:
        for side in (-1,1):
            side_x=seam+side*10*w
            p.inner([(nx+side*4*w,ny),(side_x,-7*h),(side_x,5*h),
                     (seam+side*2.5*w,7*h),(seam+side*2*w,-2*h)],cloth,clip=t)
            stroke([(nx+side*4*w,ny+1),(seam+side*2*w,-2*h),(seam+side*2.5*w,6*h)],cs,.7)
        for y in (-1,2,5):p.ellipse((seam,y*h),(.65,.65),pal['gold'],ink,.28)
    # Belt and garment are authored on the appropriate chest plane. The
    # front buckle and apron are never visible on the rear view.
    xleft=min(x for x,y in t if y>0)-.15; xright=max(x for x,y in t if y>0)+.15
    ybelt=6.1*h if look['torso']!='barrel' else 6.5*h
    if outfit=='tunic':
        hem=[(xleft,ybelt),(xright,ybelt-.5),(xright-.5,14*h,True),
             (seam+2*w,14.4*h,True),(seam,13.1*h,True),(seam-2*w,14.2*h,True),
             (xleft+.7,13.3*h,True)]
        p.shape(hem,cloth,ink,L.OW,shade=cs,d=(1.2,1.2),corner_n=3)
        stroke([(xleft+2,ybelt+3),(xleft+4,13*h)],L.blend(cl,cloth,.55),.62)
    elif outfit in ('loincloth','hide','kilt','bard'):
        if outfit=='kilt':
            panel=[(xleft+.4,ybelt+2),(xright-.3,ybelt+2),(xright-.4,17.8,True),
                   (seam+1.8*w,18.6,True),(seam,17.0,True),(seam-2*w,18.5,True),
                   (xleft+.5,17.5,True)]
        else:
            c=belt
            panel=[(c-4.8*w,ybelt+1),(c+4.5*w,ybelt+1),
                   (c+5.5*w,16.5*h,True),(c+.3*w,15.5*h,True),(c-4.7*w,16.9*h,True)]
        p.shape(panel,cloth,ink,L.OW,shade=cs,light=cl,d=(1.0,1.2),corner_n=3)
        stroke([(panel[0][0]+2,ybelt+3),(panel[-1][0]+3,panel[-1][1]-.5)],cs,.65)
        if outfit=='kilt':
            for x in (seam-4*w,seam+3*w):
                p.line([(x,ybelt+3),(x+.4,17.0)],cs,.65)
    elif outfit=='host' and not back:
        p.shape([(belt-5*w,ybelt),(belt+5*w,ybelt),(belt+6*w,20*h,True),
                 (belt-5*w,20*h,True)],pal['apron'],ink,L.OW*.85,shade=pal['apron_sh'],d=(1.2,1.3))
    band=[(xleft,ybelt-1.2),(seam,ybelt),(xright,ybelt-1.),(xright,ybelt+2.2),
          (seam,ybelt+3.5),(xleft,ybelt+2.1)]
    band_col=pal['belt'] if shirt or outfit=='kilt' else cloth
    band_sh=pal['leather'] if shirt or outfit=='kilt' else cs
    p.shape(band,band_col,ink,L.OW*.72,shade=band_sh,d=(.6,.9),corner_n=3)
    if outfit=='tunic' and not back:
        p.shape([(belt-1.9,ybelt-.3),(belt+1.9,ybelt-.3),(belt+1.9,ybelt+3.1),(belt-1.9,ybelt+3.1)],
                pal['buckle'],ink,.45,corner_n=1)
        p.inner([(belt-.9,ybelt+.5),(belt+.9,ybelt+.5),(belt+.9,ybelt+2.3),(belt-.9,ybelt+2.3)],band_col,corner=True)
    if outfit=='hide' or 'harness' in look['gear']:
        # One diagonal strap crosses the chest and also wraps the back.
        # The buckle is on the front and the rear has just leather.
        # Harness is on the anatomical nonweapon shoulder. When the
        # canonical turn is reflected, change the projected attachment
        # before reflection, rather than moving the strap across the chest.
        shoulder=g['near' if opposite else 'far']
        a=(shoulder[0]+(.5 if opposite else -.5),shoulder[1]-2)
        b=(xright-2 if opposite else xleft+2,ybelt+1)
        if back:a=(g['near'][0],g['near'][1]-2);b=(xleft+2,ybelt+1)
        p.inner([(a[0]-1.4*w,a[1]),(a[0]+1.4*w,a[1]),(b[0]+1.4*w,b[1]),(b[0]-1.4*w,b[1])],pal['leather'],clip=t,corner=True)
        if not back:
            c=lerp_tuple(a,b,.52);p.ellipse(c,(1.4,1.4),pal['iron'] if outfit=='kilt' else pal['bone'],ink,.45)
    if 'rope' in look['gear']:
        for i in range(9):
            x=xleft+(xright-xleft)*i/8
            p.ellipse((x,ybelt+1), (1.8,1.2),pal['rope'],ink,.3)
    if 'lute' in look['gear']:
        # Visible end of the instrument slung behind the near shoulder.
        p.shape([(xleft+1,-7*h),(xleft-5,-17*h),(xleft-7,-16*h),(xleft-1,-5*h)],pal['wood'],ink,.7,shade=pal['wood_sh'])
        if back:p.ellipse((xleft+5,2*h),(6*w,8*h),pal['wood'],ink,.8)


# Separate head silhouettes. Each row: forehead, temples, cheek/jaw widths,
# chin, ear length and angle, and distinct front/quarter nose landmarks.
_HEAD = {
    'round':(12.5,11.5,9.6,11.8,28,-17,4.4,7.5),
    'hook':(12.,11.2,8.8,11.4,29,-18,4.3,9.2),
    'bulb':(13.3,14.1,12.5,13.4,26,-5,5.7,9.5),
    'brute':(12.8,14.4,13.1,14.2,23,-12,5.0,8.8),
    'host':(12.3,12.6,10.6,12.5,30,-4,5.7,9.5),
}


def _head_data(painter, yaw):
    a,b,c,chin,ear,tip,nose,noseq=_HEAD[painter.L['head']]
    hs=painter.L['head_scale']
    if yaw==1.:
        cran=[(-a,-3),(-a*.85,-9),(-a*.38,-13),(0,-13.5),(a*.38,-13),(a*.85,-9),(a,-3),
              (b,3),(c,chin-2),(0,chin),(-c,chin-2),(-b,3)]
        eyes=[(-6.4,-3.5,1.,-1),(6.4,-3.5,1.,1)]
        center=0.; jaw_width=c*(.84 if painter.L['head']=='brute' else .76)
        nose_pts=[(-nose*.48,-4),(-nose*.80,-.4),(-nose,2),(-nose*.63,4),(0,4.7),(nose*.63,4),(nose,2),(nose*.80,-.4),(nose*.48,-4),(0,-5)]
        ears=[(-1,-a*.79,-4,-ear,tip),(1,a*.79,-4,ear,tip)]
    else:
        # Three-quarter head: wide visible cheek on the near (left) side,
        # narrow far cheek, shifted nose bridge and asymmetric eye planes.
        cran=[(-a-1,-3),(-a*.87,-9),(-5,-13),(2,-13.2),(9,-11.3),(13,-7),(13.5,-1.5),
              (15.5,3.2),(13.9,chin-2),(6,chin),(-c*.55,chin-.5),(-b,5)]
        eyes=[(-.4,-3.5,1.,-1),(11.5,-3.8,.49,1)]
        center=7.2;jaw_width=c*.64
        nose_pts=[(6,-4.5),(10,-3.1),(noseq+8.7,.9,True),(noseq+6,3.9),(9,4.5),(5.5,2),(5,-.3)]
        ears=[(-1,-a*.73,-4,-ear,tip),(1,11.2,-5,ear*.67,tip-2)]
    return dict(cran=L.scaled(cran,hs),nose=L.scaled(nose_pts,hs),eyes=eyes,ears=ears,
                center=center, jaw_width=jaw_width,chin=chin,hs=hs)


def ear(painter,S,yaw,far,*,opposite=False):
    yaw=head_yaw(yaw)
    g=_head_data(painter,yaw)
    ring = 'earring' in painter.L['hats'] and far == opposite
    return L.piece(painter.key('directional_ear',yaw,far,ring),44,S,
                   lambda p:_paint_ear(p,painter,g,g['ears'][1 if far else 0],far and yaw<1,ring))


def _paint_ear(p,painter,g,data,far,ring):
    side,root,ry,tip,ty=data; hs=g['hs'];pal=painter.pal;ink=pal['ink']
    fill=pal['skin_far'] if far else pal['skin'];sh=pal['skin_far_sh'] if far else pal['skin_sh']
    mid=(root+tip)*.5
    shape=[(root,ry-3.5),(mid,ry-5),(tip,ty,True),(mid,ry+3.6),(root,ry+6)]
    p.shape(L.scaled(shape,hs),fill,ink,L.OW,shade=sh,light=None if far else pal['skin_lt'],d=(1.1,1.4))
    inside=[(root+side*1.7,ry-1.7),(mid,ry-3),(tip-side*3,ty+1.6),(mid,ry+1.9),(root+side*1.5,ry+3.5)]
    col=L.blend(pal['ear_in'],sh,.32 if far else .13)
    p.inner(L.scaled(inside,hs),col,clip=L.scaled(shape,hs))
    p.line(L.scaled([(root+side*2,ry-.8),(mid,ry+.9),(root+side*1.4,ry+3)],hs),sh,.65*hs)
    if ring:
        p.ellipse(((mid+tip)*.5*hs,(ry+ty)*.5*hs+2), (1.65,1.9),pal['gold'],ink,.45)


def head(painter,S,yaw,blink,squint,dead,mouth,*,opposite=False):
    yaw=head_yaw(yaw)
    opposite = opposite and any(hat in painter.L["hats"] for hat in ("iron_cap", "plumed_hat"))
    return L.piece(painter.key('directional_head',yaw,painter.eye_inset,painter.eye_socket_darkness,
                               blink,squint,dead,mouth,opposite),44,S,
                   lambda p:_paint_head(p,painter,_head_data(painter,yaw),yaw,blink,squint,dead,mouth,opposite))


def _paint_head(p,painter,g,yaw,blink,squint,dead,mouth,opposite):
    pal,ink,kind=painter.pal,painter.pal['ink'],painter.L['head'];hs=g['hs'];front=yaw==1
    cran=g['cran'];nose=g['nose'];cx=g['center'];jw=g['jaw_width'];chin=g['chin']
    def P(points):return L.scaled(points,hs)
    def pos(x,y):return x*hs,y*hs
    p.shape(cran,pal['skin'],ink,L.OW,shade=pal['skin_sh'],light=pal['skin_lt'],d=(1.8,2.4))
    p.inner(P([(-9,-8),(-4,-11),(4,-10),(8,-7),(5,-5),(-5,-5)]),
            L.blend(pal['skin'],pal['skin_lt'],.30),clip=cran)
    for ex,ey,ratio,side in g['eyes']:
        delta=painter.eye_inset-.25; depth=max(0.,delta/.75)
        ex+=(-side*.45 if front else -.8)*delta; ey-=.45*delta
        ew=2.8*ratio*(1-.14*delta); eh=(3.0 if painter.L['eye']=='glow' else 2.5)*(1-.18*delta)*max(.35,1-.55*squint)
        if painter.eye_socket_darkness:
            orbit=L.blend(pal['skin'],pal['skin_sh'],painter.eye_socket_darkness)
            orbit=L.blend(orbit,ink,max(0.,painter.eye_socket_darkness-.5)*.46)
            pts=[(ex-ew-1,ey-.9),(ex-ew*.45,ey-eh-1.8-depth),(ex+ew*.6,ey-eh-1.2),
                 (ex+ew+.9,ey-.7),(ex+ew,ey+eh*.50+depth),(ex-ew*.8,ey+eh*.55+depth)]
            p.inner(P(pts),orbit,clip=cran)
        if dead:
            for sign in (-1,1):p.line(P([(ex-1.9,ey-1.8*sign),(ex+1.9,ey+1.8*sign)]),ink,.75)
        elif blink:
            p.line(P([(ex-ew,ey),(ex+ew,ey+.1)]),ink,.85)
        elif painter.L['eye']=='glow':
            p.ellipse(pos(ex,ey),(ew*hs,eh*hs),pal['eye'],ink,.45)
            p.ellipse(pos(ex+.5*ratio,ey-.8),(.7*ratio*hs,.85*hs),pal['eye_glow'])
        elif painter.L['eye']=='friendly':
            p.ellipse(pos(ex,ey),(ew*hs,eh*1.22*hs),pal['sclera'],ink,.45)
            pupil=ex+(.52 if not front else -side*.20)*ratio
            p.ellipse(pos(pupil,ey),(1.02*ratio*hs,1.55*hs),ink)
            p.ellipse(pos(pupil-.3,ey-.6),(.40*ratio*hs,.42*hs),pal['eye_glow'])
        else:
            p.shape(P([(ex-ew,ey),(ex-ew*.45,ey-eh),(ex+ew*.9,ey-eh*.52),
                       (ex+ew,ey+.5),(ex+ew*.45,ey+eh*.78),(ex-ew*.55,ey+eh*.65)]),
                    pal['sclera'],ink,.45,corner_n=3)
            pupil=ex+(.52 if not front else -side*.20)*ratio
            p.ellipse(pos(pupil,ey),(.92*ratio*hs,1.3*hs),ink)
            p.ellipse(pos(pupil-.22,ey-.55),(.35*ratio*hs,.38*hs),pal['eye_glow'])
        # Neutral brow has a mild slope; anger draws its inner end down.
        inner=1 if side<0 else -1
        by=ey-eh-.55
        if painter.L['eye']=='friendly' and squint < .35:
            p.line(P([(ex-ew,by-.4),(ex,by-1.2),(ex+ew,by-.4)]),ink,.65)
        else:
            p.line(P([(ex-inner*(ew+.4),by-.3),(ex,by-.55),(ex+inner*(ew+.4),by+.45+.6*squint+(0.45 if kind=='brute' else 0.))]),
                   ink,1.1 if kind=='brute' else .80)
    p.shape(nose,pal['skin'],ink,.78,shade=pal['skin_sh'],light=pal['skin_lt'],d=(1.1,1.3))
    for x in ((-2.6,2.6) if front else (cx+4.3,cx+7.1)):
        p.ellipse(pos(x,2.45),(.72*hs,.46*hs),pal['skin_sh'])
    # Cheek/jaw remain full, even with deep-set eyes. The mouth opens
    # within a separate drawn jaw contour instead of a hanging dark patch.
    y=chin-4.5;drop=3.7*mouth
    if mouth>0:
        jaw=P([(cx-jw-1.2,y-.6),(cx+jw+1,y-.6),(cx+jw+1.0,y+drop+1.6),
               (cx,y+drop+3.5),(cx-jw-1.4,y+drop+1.7)])
        p.shape(jaw,pal['skin'],ink,.8,shade=pal['skin_sh'],d=(1.,1.0))
        cavity=P([(cx-jw+.6,y),(cx+jw-.2,y),(cx+jw-.5,y+drop+1.2),(cx,y+drop+1.8),(cx-jw+.7,y+drop*.8)])
        p.inner(cavity,pal['mouth'],clip=jaw)
        p.inner(P([(cx-jw*.48,y+drop*.62),(cx+jw*.53,y+drop*.57),(cx+jw*.42,y+drop+1),(cx-jw*.38,y+drop+1.0)]),
                L.blend(pal['mouth'],pal['ear_in'],.65),clip=cavity)
    else:p.line(P([(cx-jw,y-(.7 if painter.L["eye"]=="friendly" else 0.)),(cx,y+1.1),(cx+jw,y-(.9 if painter.L["eye"]=="friendly" else .3))]),ink,.87)
    for side in (-1,1):
        fang=3.9 if kind=='brute' else 2.0 if kind!='host' else 0.
        tx=cx+side*jw*.65;ty=y+drop+.35
        if fang:
            tooth=P([(tx-.9,ty),(tx+.9,ty),(tx+.15,ty-fang,True)])
            p.inner(tooth,pal['tooth'],corner=True);p.line(tooth+[tooth[0]],ink,.42)
    if kind=='host':p.ellipse(pos(cx+1.5,y),(.85,.65),pal['gold'])
    _paint_hats(p,painter,g,front,opposite)


def _paint_hats(p,painter,g,front,opposite):
    """Front and oblique equipment contours; never rotate a profile hat."""
    pal,ink=painter.pal,painter.pal['ink'];hats=painter.L['hats']; hs=g['hs'];cx=0 if front else 1.5
    def pts(a):return L.scaled(a,hs)
    def shape(a,col,sh,lt=None,w=.85):p.shape(pts(a),col,ink,w,shade=sh,light=lt,d=(.9,1.2))
    def side_marker(points):
        return [(-x,y,*flags) for x,y,*flags in points] if opposite else points
    if 'iron_cap' in hats:
        shape([(-12,-4),(-11,-9),(-6,-13),(cx,-14),(8,-12),(12,-7),(13,-4),
               (cx,-6),(-8,-4.4)],pal['iron'],pal['iron_sh'],pal['iron_lt'])
        p.line(pts([(-11,-5),(cx,-6.8),(12,-5)]),pal['iron_lt'],.65)
        for x in (-8,cx,8):p.ellipse((x*hs,-7*hs),(.65,.65),pal['iron_lt'])
        # Single horn on the same anatomical near side as the profile cap.
        shape(side_marker([(-5,-13),(-7,-18),(-11,-21,True),(-9,-15),(-8,-12)]),pal['bone'],pal['bone_sh'])
    if any(x in hats for x in ('hood','bandana','headwrap','feathers')):
        shape([(-13,-4),(-11,-10),(-6,-14),(cx,-15),(9,-13),(13,-8),(12,-5),
               (cx,-9),(-8,-6)],pal['cloth'],pal['cloth_sh'],pal['cloth_lt'])
        p.line(pts([(-11,-7),(cx,-11),(10,-8)]),pal['cloth_sh'],.65)
        if 'bandana' in hats or 'headwrap' in hats:
            shape([(-10,-5),(-17,-2),(-19,5,True),(-13,1),(-10,-2)],pal['cloth'],pal['cloth_sh'])
        if 'feathers' in hats:
            for x,dx,yy,col in ((-5,-4,-23,pal['cloth']),(-1,0,-25,pal['eye']),(3,5,-22,pal['cloth_lt'])):
                shape([(x-1,-12),(x+dx-1,yy+3),(x+dx,yy,True),(x+2,-14)],col,pal['cloth_sh'],w=.6)
    if 'caps_crown' in hats:
        shape([(-11,-10),(cx,-13),(11,-10),(11,-7),(cx,-9),(-11,-7)],pal['gold'],pal['gold_sh'])
        for x in (-8,-2,4,9):
            p.ellipse((x*hs,-12*hs),(2*hs,2.5*hs),pal['gold'],ink,.7)
            p.ellipse((x*hs,-12.3*hs),(.65,.65),L.H('#C0392B'))
    if 'plumed_hat' in hats:
        shape([(-9,-8),(-8,-16),(cx,-19),(9,-15),(10,-8)],pal['cloth'],pal['cloth_sh'],pal['cloth_lt'])
        p.inner(pts([(-8,-11),(9,-11),(9,-9),(-8,-9)]),pal['gold'],corner=True)
        shape([(-16,-7),(cx,-10),(16,-7),(12,-5),(cx,-6),(-14,-5)],pal['cloth'],pal['cloth_sh'])
        shape(side_marker([(-4,-16),(-12,-22),(-22,-24,True),(-15,-18),(-6,-13)]),pal['bone'],pal['bone_sh'])
    if 'scarf' in hats:
        shape([(-9,9),(cx,11),(10,9),(10,13),(cx,15),(-9,12)],pal['cloth'],pal['cloth_sh'],pal['cloth_lt'])
        shape([(-6,12),(-12,18),(-9,20,True),(-3,13)],pal['cloth'],pal['cloth_sh'])
    if 'mustache' in hats:
        cx=g['center'];
        for side in (-1,1):
            shape([(cx,5),(cx+side*4,5.6),(cx+side*7,3.8,True),(cx+side*6.3,7.1),(cx+side*2,7)],L.H('#3A2A1C'),L.H('#241B13'),w=.55)
    if 'nose_ring' in hats:
        p.arc(((g['center']+(.0 if front else 5.5))*hs,4.1*hs),1.9*hs,300,200,pal['gold'],.85)


def limb_tones(pal, near, yaw):
    """Depth tint, not anatomical skin color. Front limbs share one palette.

    The quarter view still has slight recession, but never inherits the
    full profile's dark far-leg silhouette.
    """
    depth = 0. if near else max(0., 1. - max(0., yaw))**2
    return (L.blend(pal['skin'], pal['skin_far'], depth),
            L.blend(pal['skin_sh'], pal['skin_far_sh'], depth))


def foot(painter,S,near,yaw):
    """An authored toe-facing-view foot; planted sole is still y=3.6."""
    yaw=head_yaw(yaw);pal=painter.pal;k=1+.3*(painter.L['limb']-1)
    def paint(p):
        if yaw==1:
            contour=[(-3.9,-2.3),(0,-3.5),(3.8,-2.1),(6.4,1.2),(6.2,3.6,True),
                     (-6.1,3.6,True),(-6.5,1.1)]
            toes=[(-2.8,1),(0,1.2),(2.8,1)]
        else:
            contour=[(-4.6,-1.6),(-1.1,-3.3),(3.1,-2.5),(8.8,-.1),(11,2.4),(8.5,3.6),(-3.5,3.6),(-5.1,1.0)]
            toes=[(3.3,.8),(6.1,1.0),(8.5,1.7)]
        fill,sh=limb_tones(pal,near,yaw)
        p.shape(L.scaled(contour,k,(0,3.6)),fill,pal['ink'],L.OW,shade=sh,light=pal['skin_lt'],d=(.9,1.1))
        for x,y in toes:
            p.line(L.scaled([(x-.6,y-.4),(x,y+1.4)],k,(0,3.6)),sh,.5)
            p.inner(L.scaled([(x-.5,2.6),(x+.65,2.7),(x+.15,3.5)],k,(0,3.6)),pal['nail'],corner=True)
    return L.piece(painter.key('directional_foot',yaw,near),24,S,paint)


def hand(painter,S,near,yaw):
    """Paired palm/knuckle geometry in the grip's local +x frame.

    The opposite hand has its thumb on the other side of the grip axis.
    The pivot remains the wrist/grip center; no weapon translation follows
    from the hand artwork. The scene reflection then reflects the whole
    anatomical assembly, not just its sword.
    """
    yaw=head_yaw(yaw);pal=painter.pal;k=1+.45*(painter.L['limb']-1)
    def paint(p):
        fill,sh=limb_tones(pal,near,yaw)
        def points(pts):
            return L.scaled([(x,y if near else -y,*flags) for x,y,*flags in pts],k)
        contour=points([(-3.2,-1.5),(-1.8,-3),(1,-3.4),(3.2,-2.5),(3.9,.2),
                        (3,2.8),(0,3.2),(-2.7,2)])
        p.shape(contour,fill,pal['ink'],L.OW,shade=sh,d=(.8,.9))
        p.inner(points([(-2,-1.8),(1,-2.6),(2.8,-1.5),(1.8,.2),(-1.6,.4)]),
                L.blend(fill,pal['skin_lt'],.35),clip=contour)
        for x in (.3,1.9):p.line(points([(x,-2.5),(x+.3,-.7)]),sh,.5)
        # Opposing thumb pad, separated from the finger row.
        thumb=points([(-2,.5),(-.45,-.25),(1.4,.65),(.9,2.0),(-1.1,2.1)])
        p.inner(thumb,L.blend(fill,pal['skin_lt'],.24),clip=contour)
        p.line(points([(-1.8,.5),(-.2,-.1),(1.4,.7),(.9,2)]),sh,.6)
    return L.piece(painter.key('directional_hand',yaw,near),10,S,paint)
