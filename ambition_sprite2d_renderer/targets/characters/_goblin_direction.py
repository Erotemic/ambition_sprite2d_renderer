"""Authored horizontal projections for the shared goblin rig.

Yaw is expressed relative to a right-facing profile: 0 = profile,
.5 = front three-quarter, 1 = front, -.5 = rear three-quarter.
Each principal chest and head is drawn in its own local frame. Intermediate
chests interpolate anatomical landmarks, never pixels from a side image.
The chest drawing and joint layout use exactly the same shoulder landmarks.
"""
from __future__ import annotations

from . import _goblin_look as L


def chest_yaw(twist, yaw=0.):
    value = yaw if yaw else -.5 * twist
    return round(8 * max(-.5, min(1., value))) / 8


def head_yaw(yaw):
    return round(2 * max(0., min(1., yaw))) / 2


def _mix(a, b, u):
    return tuple(x + (y-x)*u for x,y in zip(a,b))


# Each outline is a closed anatomical contour, from the near shoulder,
# over the collar and far shoulder, to the lower rib cage and belt. These
# are four different projections, not a horizontal scale of one contour.
# shoulder pairs and neck are in the very same body-local coordinates.
_CHESTS = {
    -.5: dict(outline=[(-12,-7),(-8,-12),(0,-13),(9,-11),(13,-6),
                         (12,2),(9,10),(1,11),(-8,10),(-13,3)],
               near=(7,-8),far=(-9,-8),neck=(2,-10),seam=9.,belt=2.),
    0.: dict(outline=[(-10,-7),(-6,-11),(1,-12),(7,-10),(11,-5),
                        (12,2),(8,10),(0,11),(-8,9),(-11,2)],
              near=(-1,-8),far=(3.5,-8.5),neck=(5,-9),seam=8.,belt=6.),
    .5: dict(outline=[(-14,-7),(-10,-11),(-1,-12),(8,-11),(13,-6),
                        (13,2),(10,10),(1,12),(-9,10),(-13,3)],
              near=(-10,-8),far=(9,-8.5),neck=(2,-10),seam=4.,belt=3.5),
    1.: dict(outline=[(-15,-7),(-11,-11),(0,-12),(11,-11),(15,-7),
                       (14,2),(10,10),(0,11.5),(-10,10),(-14,2)],
             near=(-13.4,-7.5),far=(13.4,-7.5),neck=(0,-10),seam=0.,belt=0.),
}

# Barrel shoulders are broader and taller. Pot bellies remain low and full.
# These dimensions vary the new anatomical landmarks, not finished images.
_BODY = {'round':(1.,1.,0.), 'lean':(1.02,1.0,-.35),
         'pot':(1.07,.96,2.0), 'barrel':(1.37,1.30,1.1)}


def chest_geometry(look, yaw):
    """Return outline, paired shoulder locations, neck and clothing centerline."""
    yaw = chest_yaw(0., yaw)
    keys=sorted(_CHESTS)
    lo=max(k for k in keys if k<=yaw); hi=min(k for k in keys if k>=yaw)
    u=(yaw-lo)/(hi-lo) if hi!=lo else 0.
    a,b=_CHESTS[lo],_CHESTS[hi]
    w,h,belly=_BODY[look['torso']]
    def pt(p):
        x,y=p
        return (x*w + (belly*max(0.,y)/12 if yaw<.75 else 0.), y*h)
    outline=[pt(_mix(p,q,u)) for p,q in zip(a['outline'],b['outline'])]
    near,far,neck=(pt(_mix(a[k],b[k],u)) for k in ('near','far','neck'))
    # Retain the established heavy shoulder height, including the armor
    # socket, while allowing the paired roots to follow the wider chest.
    if look['torso']=='barrel':
        near=(near[0],near[1]-.5); far=(far[0],far[1]-.5)
    return dict(outline=outline, near=near, far=far, neck=neck,
                seam=(a['seam']+(b['seam']-a['seam'])*u)*w,
                belt=(a['belt']+(b['belt']-a['belt'])*u)*w,
                w=w,h=h,yaw=yaw)


def torso(painter, S, yaw, *, opposite=False):
    yaw=chest_yaw(0.,yaw)
    return L.piece(painter.key('directional_torso',yaw,opposite), 35,S,
                   lambda p: _paint_torso(p,painter,chest_geometry(painter.L,yaw),opposite=opposite))


def _paint_torso(p, painter, g, *, opposite=False):
    pal, ink, look=painter.pal,painter.pal['ink'],painter.L
    w,h,yaw=g['w'],g['h'],g['yaw']
    t=g['outline']; seam=g['seam']; belt=g['belt']; outfit=look['outfit']
    back=yaw<-.24
    def xy(x,y):return x*w,y*h
    def pts(points):return [xy(x,y) for x,y in points]
    def plane(points,col,clip=t):p.inner(points,col,clip=clip)
    def stroke(points,col,weight=.65):p.line(points,col,weight)
    skin,sh,lt=pal['skin'],pal['skin_sh'],pal['skin_lt']
    cloth,cs,cl=pal['cloth'],pal['cloth_sh'],pal['cloth_lt']
    shirt=outfit in ('tunic','host','bard')
    fill=cloth if outfit=='tunic' else pal['shirt'] if shirt else skin
    shade=cs if outfit=='tunic' else pal['shirt_sh'] if shirt else sh
    light=cl if outfit=='tunic' else L.blend(fill,pal['bone'],.18) if shirt else lt
    p.shape(t,fill,ink,L.OW,shade=shade,light=light,d=(1.8,2.1))
    # Collar/upper chest: front projections expose two pectoral planes,
    # whereas profile shows one flank and the rear projection a scapula.
    nx,ny=g['neck']; sy=-8*h
    if back:
        plane([(nx-7*w,sy),(nx-1*w,ny),(nx+5*w,sy),(nx+8*w,-1*h),
               (nx+2*w,2*h),(nx-5*w,-1*h)],L.blend(fill,light,.31))
        stroke([(nx,ny+1.5),(nx-1*w,-3*h),(nx+.7*w,3*h)],L.blend(fill,shade,.74),.7)
    elif yaw>=.25:
        # Sternum remains aligned with the front surface; unequal pecs
        # in the quarter view give it volume without a dark ribcage.
        for side in (-1,1):
            span=(9.2 if side<0 else 7.4 if yaw<.75 else 9.2)*w
            edge=seam+side*span
            plane([(seam+side*.8,sy),(seam+side*3*w,-10*h),(edge,-7*h),
                   (edge+side*.6,-3*h),(seam+side*3*w,0),(seam+side*.6,-2*h)],
                  L.blend(fill,light,.28 if side<0 else .15))
            stroke([(seam+side*.9,-1.6*h),(seam+side*4.0*w,.6*h),
                    (edge,-1.4*h)],L.blend(fill,shade,.48),.55)
        if not shirt:
            plane([(seam-4*w,.8*h),(seam+4*w,.7*h),(seam+6*w,5.6*h),
                   (seam+2*w,8.8*h),(seam-4*w,8.8*h),(seam-6*w,4*h)],
                  L.blend(skin,pal['belly'],.65))
        else:
            stroke([(seam,-5*h),(seam+.4,1*h),(seam,5*h)],L.blend(fill,shade,.6),.65)
    else:
        # Side: the sternum is at the leading edge, not in the middle of
        # a frontal breastplate. Show a broad flank plane behind it.
        plane(pts([(-8,-6),(-4,-10),(3,-10),(6,-6),(5,-1),(-3,1),(-8,-1)]),
              L.blend(fill,light,.33))
        if not shirt:
            plane([(seam-3*w,-5*h),(seam+2*w,-3*h),(seam+2*w,5*h),
                   (seam-1*w,9*h),(seam-4*w,5*h)],L.blend(skin,pal['belly'],.72))
        stroke([(seam-4*w,-2*h),(seam-1*w,-1*h),(seam+.7*w,-3*h)],
               L.blend(fill,shade,.43),.6)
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
            c=0 if back else belt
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
            c=_mix(a,b,.52);p.ellipse(c,(1.4,1.4),pal['iron'] if outfit=='kilt' else pal['bone'],ink,.45)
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


def ear(painter,S,yaw,far):
    yaw=head_yaw(yaw)
    g=_head_data(painter,yaw)
    return L.piece(painter.key('directional_ear',yaw,far),44,S,
                   lambda p:_paint_ear(p,painter,g,g['ears'][1 if far else 0],far and yaw<1))


def _paint_ear(p,painter,g,data,far):
    side,root,ry,tip,ty=data; hs=g['hs'];pal=painter.pal;ink=pal['ink']
    fill=pal['skin_far'] if far else pal['skin'];sh=pal['skin_far_sh'] if far else pal['skin_sh']
    mid=(root+tip)*.5
    shape=[(root,ry-3.5),(mid,ry-5),(tip,ty,True),(mid,ry+3.6),(root,ry+6)]
    p.shape(L.scaled(shape,hs),fill,ink,L.OW,shade=sh,light=None if far else pal['skin_lt'],d=(1.1,1.4))
    inside=[(root+side*1.7,ry-1.7),(mid,ry-3),(tip-side*3,ty+1.6),(mid,ry+1.9),(root+side*1.5,ry+3.5)]
    col=L.blend(pal['ear_in'],sh,.32 if far else .13)
    p.inner(L.scaled(inside,hs),col,clip=L.scaled(shape,hs))
    p.line(L.scaled([(root+side*2,ry-.8),(mid,ry+.9),(root+side*1.4,ry+3)],hs),sh,.65*hs)
    if 'earring' in painter.L['hats'] and side<0:
        p.ellipse(((mid+tip)*.5*hs,(ry+ty)*.5*hs+2), (1.65,1.9),pal['gold'],ink,.45)


def head(painter,S,yaw,blink,squint,dead,mouth):
    yaw=head_yaw(yaw)
    return L.piece(painter.key('directional_head',yaw,painter.eye_inset,painter.eye_socket_darkness,
                               blink,squint,dead,mouth),44,S,
                   lambda p:_paint_head(p,painter,_head_data(painter,yaw),yaw,blink,squint,dead,mouth))


def _paint_head(p,painter,g,yaw,blink,squint,dead,mouth):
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
    else:p.line(P([(cx-jw,y),(cx,y+1.1),(cx+jw,y-.3)]),ink,.87)
    for side in (-1,1):
        fang=3.9 if kind=='brute' else 2.0 if kind!='host' else 0.
        tx=cx+side*jw*.65;ty=y+drop+.35
        if fang:
            tooth=P([(tx-.9,ty),(tx+.9,ty),(tx+.15,ty-fang,True)])
            p.inner(tooth,pal['tooth'],corner=True);p.line(tooth+[tooth[0]],ink,.42)
    if kind=='host':p.ellipse(pos(cx+1.5,y),(.85,.65),pal['gold'])
    _paint_hats(p,painter,g,front)


def _paint_hats(p,painter,g,front):
    """Front and oblique equipment contours; never rotate a profile hat."""
    pal,ink=painter.pal,painter.pal['ink'];hats=painter.L['hats']; hs=g['hs'];cx=0 if front else 1.5
    def pts(a):return L.scaled(a,hs)
    def shape(a,col,sh,lt=None,w=.85):p.shape(pts(a),col,ink,w,shade=sh,light=lt,d=(.9,1.2))
    if 'iron_cap' in hats:
        shape([(-12,-4),(-11,-9),(-6,-13),(cx,-14),(8,-12),(12,-7),(13,-4),
               (cx,-6),(-8,-4.4)],pal['iron'],pal['iron_sh'],pal['iron_lt'])
        p.line(pts([(-11,-5),(cx,-6.8),(12,-5)]),pal['iron_lt'],.65)
        for x in (-8,cx,8):p.ellipse((x*hs,-7*hs),(.65,.65),pal['iron_lt'])
        # Single horn on the same anatomical near side as the profile cap.
        shape([(-5,-13),(-7,-18),(-11,-21,True),(-9,-15),(-8,-12)],pal['bone'],pal['bone_sh'])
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
        shape([(-4,-16),(-12,-22),(-22,-24,True),(-15,-18),(-6,-13)],pal['bone'],pal['bone_sh'])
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
