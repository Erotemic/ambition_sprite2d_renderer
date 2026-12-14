"""Natural mountain scenery. All surfaces are flat XY elevations."""
from functools import lru_cache, partial
from math import sin, cos, pi
from random import Random

import numpy as np
from PIL import Image, ImageChops, ImageFilter

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import clipped, contour_mask, tint


PALETTES = {
    'granite': ('#56564f', '#66645a', '#767065', '#80796b', '#494c48', '#908675'),
    'slate': ('#3c494b', '#48575a', '#536266', '#647175', '#344144', '#778183'),
    'wet': ('#354c4a', '#435b57', '#4c6660', '#59776c', '#2b413f', '#769082'),
    'deep': ('#263338', '#2e3a40', '#38444a', '#435158', '#202a30', '#536067'),
    'limestone': ('#69736b', '#7e8679', '#909587', '#a6a998', '#4a5a53', '#babba6'),
}


def soften(points, closed=False):
    """Round the small corners but keep the main fracture directions."""
    out=[] if closed else [points[0]]
    pairs=zip(points,points[1:]+([points[0]] if closed else []))
    for a,b in pairs:
        for t in (.18,.82):
            out.append((a[0]*(1-t)+b[0]*t,a[1]*(1-t)+b[1]*t))
    if not closed:
        out.append(points[-1])
    return out


def bedding_profile(w,h,rng,material):
    """Long inclined beds with a few small changes in direction."""
    xs=[-w*.2,0]
    while xs[-1]<w*1.2:
        xs.append(xs[-1]+w*rng.uniform(.14,.38))
    dip=rng.uniform(-.28,.36)
    knots=[(x,dip*(x-w*.5)+h*rng.uniform(-.038,.038)) for x in xs]
    samples=[]
    for (x0,y0),(x1,y1) in zip(knots,knots[1:]):
        n=max(2,int((x1-x0)/8))
        for i in range(n):
            t=i/n
            samples.append((x0+(x1-x0)*t,y0+(y1-y0)*t))
    samples.append(knots[-1])
    return samples


def mineral_field(size, seed, spacing, periodic=False):
    """Sample a fixed mineral field in logical units, not render pixels."""
    w,h=size
    sx,sy=spacing
    rng=np.random.default_rng(seed)
    nx,ny=max(3,round(w/sx)),max(3,round(h/sy))
    cells=rng.integers(0,256,(ny,nx),dtype=np.uint8)
    if periodic:
        # Wrap the coarse lattice. Its pixel centers share one period.
        cells=np.pad(cells,2,mode='wrap')
        field=Image.fromarray(cells).resize(size,Image.Resampling.BICUBIC,
                                             box=(2,2,nx+2,ny+2))
    else:
        field=Image.fromarray(cells).resize(size,Image.Resampling.BICUBIC)
    return np.asarray(field,dtype=np.float32)/255.-.5


def mottled_field(size, seed, material, periodic=False):
    """Use material-specific grain and worn mineral edges at logical scale."""
    w,h=size;pal=PALETTES[material]
    from ...core.draw import rgba
    def field(k,sx,sy):
        return mineral_field(size,seed+k,(sx,sy),periodic)
    # Wide stone faces and small mineral grains have independent scales.
    # Keep the low-frequency tone restrained so it does not look like smoke.
    broad=field(1,135,110)
    patches=field(2,49,38)
    grain=field(3,4.2,3.1)
    flecks=field(4,13,8)
    fine=field(5,1.5,1.4)
    if material in ('slate','wet'):
        beds=field(6,105,9)
        relief=.52+.17*broad+.20*patches+.31*beds+.11*grain+.06*fine
        joint=np.clip((.045-abs(beds+.12*flecks))/.045,0,1)
        relief-=.035*joint
        relief+=.045*np.clip((flecks-.20)*5,0,1)
    elif material=='limestone':
        runnels=field(6,11,100)
        relief=.56+.17*broad+.13*patches+.28*runnels+.065*grain+.025*fine
        relief+=.09*np.clip((runnels+.13)*3,0,1)
    else:
        # Sharp mineral inclusions interrupt large, calmer granite surfaces.
        relief=.51+.20*broad+.21*patches+.10*flecks+.10*grain+.045*fine
        relief+=.068*np.clip((flecks+.4*grain-.19)*6,0,1)
        relief-=.063*np.clip((-flecks-.30*grain-.20)*7,0,1)
        stepped=np.round(patches*7)/7
        relief+=.10*(stepped-patches)
    # Small-scale edge accents distinguish grains without tessellating the rock.
    gy,gx=np.gradient(flecks+.28*grain)
    relief+=np.clip(-.25*gx-.34*gy,-.075,.075)
    colors=np.array([rgba(pal[4]),rgba(pal[0]),rgba(pal[2]),rgba(pal[-1])],dtype=np.float32)
    rgb=np.empty((h,w,4),dtype=np.uint8)
    for ch in range(3):
        rgb[:,:,ch]=np.interp(np.clip(relief,0,1),[0,.36,.71,1],colors[:,ch]).astype(np.uint8)
    rgb[:,:,3]=255
    return Image.fromarray(rgb)


def stone_finish(c, material, seed):
    """Paint contour wear and small mineral contrast. Do not change alpha."""
    w,h=c.size
    alpha=c.image.getchannel('A')
    mask=alpha.resize((w,h),Image.Resampling.LANCZOS)
    edge=np.asarray(mask,dtype=np.float32)/255.
    # A broad, soft contact tone and a narrower highlight on upward edges.
    # Both are color treatments of the flat silhouette.
    soft=np.asarray(mask.filter(ImageFilter.GaussianBlur(8)),dtype=np.float32)/255.
    fine=np.asarray(mask.filter(ImageFilter.GaussianBlur(2)),dtype=np.float32)/255.
    gy,gx=np.gradient(soft)
    fy,fx=np.gradient(fine)
    light=np.clip((gy+.30*gx)*11.,-.27,.28)+np.clip((fy+.25*fx)*2.3,-.14,.16)
    # Keep the effect local to the edge, with an irregular weathered finish.
    wear=mineral_field((w,h),seed+781,(23,17))
    light*=.83+.45*wear
    # Transfer fine mineral contrast onto the painted fractures as well.
    texture=mineral_field((w,h),seed+782,(5,3))
    speck=mineral_field((w,h),seed+783,(1.8,1.5))
    light+=.11*texture+.055*speck
    adjust=Image.fromarray(np.uint8(np.clip(light*.5+.5,0,1)*255)).resize(c.image.size,Image.Resampling.BILINEAR)
    factor=(np.asarray(adjust,dtype=np.float32)/255.-.5)*2.
    pixels=np.array(c.image,dtype=np.uint8)
    rgb=pixels[:,:,:3].astype(np.float32)
    # Warm mineral highlights and cool sheltered faces, not projected side faces.
    highlight=np.array((54,47,32) if material=='granite' else (43,51,47),dtype=np.float32)
    rgb=rgb*(1.+np.minimum(factor,0.)[:,:,None]*.78)+np.maximum(factor,0.)[:,:,None]*highlight
    pixels[:,:,:3]=np.uint8(np.clip(rgb,0,255))
    c.image=Image.fromarray(pixels)
    c.image.putalpha(alpha)


def moss_texture(c, seed, extent=22):
    """Grow broken, dense moss mats on the existing crown without new geometry."""
    w,h=c.size;alpha=c.image.getchannel('A')
    mask=np.asarray(alpha.resize((w,h),Image.Resampling.LANCZOS),dtype=np.uint8)
    valid=(mask>128).any(axis=0)
    top=np.argmax(mask>128,axis=0)
    yy=np.arange(h)[:,None]-top[None,:]
    broad=mineral_field((w,h),seed,(47,22))
    edges=mineral_field((w,h),seed+1,(8,5))
    grain=mineral_field((w,h),seed+2,(2.7,2.1))
    # Separate colonies by the mineral texture. Their depth varies along the lip.
    thickness=extent*(.53+1.05*np.clip(broad+.28,0,1))
    coverage=np.clip((broad+.42*edges+.16)*5,0,1)*np.clip((thickness-yy+4*edges)/4,0,1)
    coverage*=valid[None,:]&(yy>=0)&(mask>0)
    shade=np.clip(.48+.52*edges+.40*grain-.24*np.clip(yy/extent,0,1),0,1)
    pal=np.array([(49,65,43),(83,101,58),(130,140,81)],dtype=np.float32)
    rgba=np.empty((h,w,4),dtype=np.uint8)
    for ch in range(3):
        rgba[:,:,ch]=np.interp(shade,[0,.50,1],pal[:,ch]).astype(np.uint8)
    rgba[:,:,3]=np.uint8(coverage*220)
    moss=Image.fromarray(rgba).resize(c.image.size,Image.Resampling.BICUBIC)
    moss.putalpha(ImageChops.multiply(moss.getchannel('A'),alpha))
    c.image.alpha_composite(moss);c.image.putalpha(alpha)


def eroded_mass(c, contour, material, seed):
    """Fractured granite has no repeated bedding. Limestone has local runnels."""
    rng=Random(seed); w,h=c.size; pal=PALETTES[material]
    mask=contour_mask(c,contour)
    im=mottled_field(c.size,seed,material).resize(c.image.size,Image.Resampling.BICUBIC)
    im.putalpha(mask);c.image.alpha_composite(im)
    d=Canvas(c.size,super_scale=c.s)
    for i in range(max(4,int(w*h/30000))):
        x=rng.uniform(-w*.12,w*.9);y=rng.uniform(-h*.1,h*.9)
        length=rng.uniform(35,max(40,h*.64));angle=rng.choice((-1,1))
        dx=angle*length*rng.uniform(.22,.78)
        # Irregular, interrupted joint with one offset and short side fractures.
        pts=[(x,y),(x+dx*.22,y+length*.16),(x+dx*.47,y+length*.38),
             (x+dx*.42,y+length*.52),(x+dx*.79,y+length*.76),(x+dx,y+length)]
        pts=[(a+rng.uniform(-5,5),b+rng.uniform(-4,4)) for a,b in pts]
        if material=='limestone':
            pts=[(x+(a-x)*.23,b) for a,b in pts]
        col=tint(pal[4],pal[0],.15)
        d.line(pts,col,rng.uniform(1.2,3.1))
        d.line([(a+2,b-1.5) for a,b in pts[1:-1]],tint(pal[0],pal[-1],.52),1.2)
        j=rng.choice((1,2,3));a,b=pts[j]
        d.line([(a,b),(a-dx*.19,b+length*.13),(a-dx*.24,b+length*.27)],col,.95)
    # Local weathered flake groups follow fractured rock, not a tessellation.
    # Their margins stop in the surrounding mass, leaving broad stone faces.
    if material in ('granite','deep'):
        for _ in range(max(5,int(w*h/14500))):
            x=rng.uniform(-15,w+15);y=rng.uniform(0,h)
            length=rng.uniform(24,106);rise=rng.uniform(-.55,.38)*length
            a=length*rng.uniform(.10,.23);b=length*rng.uniform(.18,.32)
            pts=[(x,y),(x+length*.32,y+rise*.22-a),(x+length*.76,y+rise*.63-a*.65),
                 (x+length,y+rise),(x+length*.78,y+rise+b*.72),
                 (x+length*.34,y+rise*.48+b),(x+length*.13,y+b*.56)]
            col=tint(pal[0],rng.choice((pal[2],pal[4],pal[-1])),rng.uniform(.11,.30))
            d.poly(soften(pts,True),(*col[:3],105),None)
            if rng.random()<.74:
                edge=soften([pts[0],pts[1],pts[2],pts[3]])
                d.line(edge,tint(col,pal[-1],.37),rng.uniform(.75,1.6))
                d.line(soften([pts[4],pts[5],pts[6]]),tint(col,pal[4],.38),1.0)
    # Local chips and shallow erosion marks vary in size and orientation.
    for _ in range(max(6,int(w*h/12500))):
        x=rng.uniform(0,w);y=rng.uniform(0,h)
        for j in range(rng.randrange(9,22)):
            a=x+rng.gauss(0,20);b=y+rng.gauss(0,17);le=rng.uniform(1.0,9.0)
            dx=le*rng.uniform(.35,1);dy=le*rng.uniform(-.8,.8)
            col=tint(pal[0],rng.choice((pal[4],pal[-1])),rng.uniform(.21,.53))
            d.line([(a,b),(a+dx,b+dy)],col,rng.uniform(.55,1.5))
    clipped(c,d,mask)


def rock(c, contour, material, seed):
    """Paint broad beds and interrupted joints, not a grid of facets."""
    if material in ('granite','limestone','deep'):
        eroded_mass(c,contour,material,seed)
        stone_finish(c,material,seed)
        return
    rng=Random(seed);w,h=c.size;pal=PALETTES[material]
    c.poly(contour,pal[0],None)
    d=Canvas(c.size,super_scale=c.s)
    bed=bedding_profile(w,h,rng,material)
    xlist=[x for x,_ in bed]
    # A layer thickness changes independently along the length of the bed.
    rows=[[(x,y-h*.8-80) for x,y in bed]]
    thin=material in ('slate','wet')
    while min(y for _,y in rows[-1])<h+65:
        thickness=rng.uniform(18,64) if thin else rng.uniform(38,113)
        if rng.random()<.22:thickness*=1.65
        left=rng.uniform(.70,1.15);right=rng.uniform(.70,1.15)
        row=[(x,y+thickness*(left+(right-left)*(x+w*.2)/(w*1.4))) for x,y in rows[-1]]
        rows.append(row)
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        col=tint(pal[0],rng.choice(pal[:4]),rng.uniform(.28,.82))
        d.poly(a+b[::-1],col,None)
        # Long weathering marks terminate within the bed. They are not block sides.
        for _ in range(rng.randint(2,5)):
            j=rng.randrange(0,len(a)-5);k=min(len(a),j+rng.randint(9,46))
            t=rng.uniform(.18,.85);width=rng.uniform(.035,.24)
            upper=[];lower=[]
            for n in range(j,k):
                x,y=a[n];delta=b[n][1]-y
                v=t+.06*sin(n*.19+i)
                taper=max(0.,sin(pi*(n-j)/max(1,k-j-1)))**.65
                upper.append((x,y+(v-width*taper*.5)*delta))
                lower.append((x,y+(v+width*taper*.5)*delta))
            shade=tint(col,rng.choice((pal[4],pal[-1])),rng.uniform(.10,.26))
            d.poly(upper+lower[::-1],shade,None)
        # Strong seams are sparse, with fine bedding on the slate.
        if thin or rng.random()<.68:
            j=rng.randrange(0,max(1,len(a)//4));k=rng.randrange(max(j+4,len(a)*2//3),len(a)+1)
            seam=a[j:k]
            d.line(seam,tint(col,pal[4],.66),rng.uniform(.85,2.0) if thin else rng.uniform(1.1,2.4))
            if rng.random()<.66:
                d.line([(x,y+2.4) for x,y in seam[2:-2]],tint(col,pal[-1],.29),.85)
        if thin and rng.random()<.68:
            t=rng.uniform(.28,.7)
            fine=[(x,y+t*(b[n][1]-y)) for n,(x,y) in enumerate(a)]
            j=rng.randrange(0,len(fine)//3);k=rng.randrange(len(fine)*2//3,len(fine)+1)
            d.line(fine[j:k],tint(col,pal[4],.36),.75)
    # A few irregular faults cross the beds, change direction and branch.
    for _ in range(max(3,int(w/170))):
        x=rng.uniform(-w*.08,w*.96);y=rng.uniform(-h*.15,h*.75)
        length=rng.uniform(h*.19,h*.68);dx=rng.uniform(-.68,.68)*length
        pts=[(x,y)];n=rng.randrange(4,8)
        for j in range(1,n+1):
            t=j/n
            pts.append((x+dx*t+rng.uniform(-.035,.035)*length,y+length*t+rng.uniform(-.025,.025)*length))
        pts=soften(pts)
        d.line(pts,tint(pal[4],'#182526',.22),rng.uniform(1.1,2.4))
        d.line([(x+1.5,y) for x,y in pts[2:-2]],tint(pal[0],pal[-1],.36),.7)
        j=rng.randrange(2,len(pts)-3);x,y=pts[j];sign=rng.choice((-1,1))
        d.line(soften([(x,y),(x+sign*length*.08,y+length*.08),
                       (x+sign*length*.20,y+length*.20),(x+sign*length*.22,y+length*.32)]),
               tint(pal[0],pal[4],.75),.9)
    # Small clusters of weathered surface marks. Avoid a uniform speckle grid.
    for _ in range(max(10,int(w*h/9000))):
        x=rng.uniform(0,w);y=rng.uniform(0,h)
        for j in range(rng.randint(12,30)):
            px=x+rng.gauss(0,24);py=y+rng.gauss(0,12);le=rng.uniform(1,6)
            d.line([(px,py),(px+le,py+le*rng.uniform(-.22,.22))],
                   tint(pal[0],rng.choice((pal[4],pal[-1])),.25),rng.uniform(.55,1.1))
    # Damp stone has diffuse streaks with rounded ends, not triangular plates.
    if material in ('wet','slate'):
        for _ in range(max(3,int(w/100))):
            x=rng.uniform(16,w-16);y=rng.uniform(0,h*.65);le=rng.uniform(18,max(22,h*.40))
            a=rng.uniform(2,10);path=soften([(x-a,y),(x+a,y),(x+a*.55,y+le*.4),
                   (x+a*.18,y+le),(x-a*.22,y+le*.87),(x-a*.68,y+le*.36)],True)
            d.poly(path,'#8aa99a28' if material=='wet' else '#b8b2a11c',None)
            d.line([(x,y+4),(x-1,y+le*.44),(x+.4,y+le*.81)],'#b0c1aa35',.8)
    clipped(c,d,contour_mask(c,contour))
    grain=mottled_field(c.size,seed+817,material).resize(c.image.size,Image.Resampling.BICUBIC)
    grain.putalpha(c.image.getchannel('A').point(lambda a: round(a*.29)))
    c.image.alpha_composite(grain)
    stone_finish(c,material,seed)


def face(c, material, seed, aperture=False, shape='chamber'):
    """A rock face with optional irregular, transparent cavern opening."""
    w,h=c.size;rng=Random(seed+108)
    outline=soften([(w*x,h*y) for x,y in [(.04,.20),(.10,.075),(.26,.035),(.43,.046),
        (.57,.027),(.82,.055),(.95,.105),(.975,.27),(.95,.48),(.978,.71),(.92,.955),
        (.72,.967),(.48,.958),(.28,.973),(.085,.953),(.035,.81),(.055,.63),(.03,.43)]],True)
    rock(c,outline,material,seed)
    if not aperture:return
    # Different roof and side profiles make chambers wider than a fissure.
    if shape=='chamber':
        pts=[(.13,.84),(.12,.66),(.17,.48),(.19,.30),(.27,.22),(.43,.17),(.62,.20),
             (.74,.25),(.81,.39),(.80,.54),(.86,.70),(.83,.87),(.65,.90),(.49,.83),(.32,.88)]
    elif shape=='cleft':
        pts=[(.35,.91),(.28,.78),(.34,.59),(.30,.42),(.37,.23),(.47,.12),(.54,.17),
             (.57,.32),(.66,.48),(.61,.61),(.65,.80),(.58,.90),(.48,.85)]
    elif shape=='open':
        pts=[(.08,.83),(.08,.58),(.15,.35),(.24,.22),(.39,.13),(.61,.15),
             (.75,.21),(.88,.34),(.91,.62),(.88,.88),(.72,.92),(.45,.89),(.20,.91)]
    else:
        pts=[(.10,.76),(.15,.53),(.22,.42),(.29,.31),(.47,.27),(.58,.19),(.76,.24),
             (.87,.38),(.85,.52),(.91,.68),(.78,.80),(.66,.86),(.44,.82),(.27,.90)]
    cut=soften([(w*(x+rng.uniform(-.012,.012)),h*(y+rng.uniform(-.013,.013))) for x,y in pts],True)
    mask=c.image.getchannel('A');d=Canvas(c.size,super_scale=c.s)
    # Dark weathered edges separate the rock from the actual rear scenery.
    d.line(cut+[cut[0]],tint(PALETTES[material][4],'#182527',.42),7)
    clipped(c,d,mask)
    c.image.putalpha(ImageChops.subtract(c.image.getchannel('A'),contour_mask(c,cut)))


def rim(c, material, seed, roof):
    """Asymmetric ledges with long shelves and localized fractures."""
    w,h=c.size;rng=Random(seed)
    # Unequal widths and clustered height changes, not a sawtooth.
    us=[0,.08,.18,.29,.41,.57,.70,.83,.94,1]
    ys=[.07,.18,.32,.28,.47,.43,.28,.36,.15,.055]
    if rng.random()<.5:ys[1:-1]=ys[1:-1][::-1]
    ys=[max(.05,min(.57,v+rng.uniform(-.11,.11))) for v in ys]
    # Keep the shelf or ceiling within the original logical frame.
    profile=soften([(16+(w-32)*u,16+(h-32)*a if roof else h-16-(h-32)*a)
                     for u,a in zip(us,ys)])
    contour=profile+[(w-16,14 if roof else h-14),(16,14 if roof else h-14)]
    rock(c,contour,material,seed+1)
    d=Canvas(c.size,super_scale=c.s)
    d.line(profile,tint(PALETTES[material][-1],PALETTES[material][0],.61),1.15)
    clipped(c,d,contour_mask(c,contour))


def buttress(c, material, seed):
    w,h=c.size;rng=Random(seed)
    points=[(.09,.97),(.13,.81),(.23,.64),(.27,.46),(.31,.30),(.28,.18),(.39,.055),
            (.60,.032),(.68,.16),(.72,.34),(.70,.54),(.79,.70),(.87,.86),(.94,.97)]
    outline=soften([(w*(x+rng.uniform(-.024,.024)),h*y) for x,y in points],True)
    rock(c,outline,material,seed)


def calcite(c, seed, hanging=True):
    """Minerals grow in uneven groups from a shared base."""
    w,h=c.size;rng=Random(seed)
    def xy(x,y):return (x,y if hanging else h-y)
    base=soften([xy(18,19),xy(w-18,19),xy(w-24,34),xy(w*.72,45),
                 xy(w*.45,37),xy(w*.28,51),xy(22,36)],True)
    c.poly(base,'#526b62',None)
    # Broad, blunt flows alternate with isolated narrow deposits.
    for center in (.19,.53,.79):
        center=w*(center+rng.uniform(-.06,.06))
        for i in range(rng.randrange(3,6)):
            x=max(29,min(w-29,center+rng.uniform(-27,27)))
            r=rng.uniform(4,13);le=rng.uniform(h*.23,h*.78)
            if i==0:le*=1.14;r*=1.3
            dx=rng.uniform(-5,5)
            p=soften([xy(x-r,25),xy(x+r,25),xy(x+r*.76,le*.47),
                      xy(x+dx+r*.25,le*.90),xy(x+dx,le+3),xy(x+dx-r*.32,le*.89),
                      xy(x-r*.58,le*.52)],True)
            col=rng.choice(('#778d81','#a0ad9d','#6d897f','#8caa9a','#647e75'))
            c.poly(p,col,None)
            c.line(soften([xy(x-r*.40,32),xy(x-r*.25,le*.60),xy(x+dx-1,le-3)]),
                   tint(col,'#c7ccba',.35),1.0)
            c.line([xy(x+r*.55,34),xy(x+r*.30,le*.58)],tint(col,'#344e48',.28),.8)


def vein(c, seed):
    """A thin quartz seam for a rock face. This is not a collectible."""
    w,h=c.size;rng=Random(seed)
    points=[(15+w*.9*i/16,h*.55+sin(i*.57)*h*.15+i*h*.015+rng.uniform(-4,4)) for i in range(17)]
    c.line(points,'#445353',12)
    for i,(a,b) in enumerate(zip(points,points[1:])):
        x,y=a;u,v=b;n=rng.uniform(2,7)
        c.poly([(x,y-n),(u,v-n*.5),(u,v+n*.8),(x,y+n)],rng.choice(('#a6a899','#c0bba4','#8f9c95','#9aaea7')),None)
        if i%3==1:
            c.line([(x,y),(x+7,y-13),(x+20,y-20)],'#9aab9e',1.7)
    c.line(points,'#c9cab6',.85)


def roots(c, seed):
    w,h=c.size;rng=Random(seed)
    for i in range(7):
        x=w*(.12+i*.126); end=rng.uniform(h*.30,h*.87); drift=rng.uniform(-54,54)
        points=[(x,15),(x+drift*.17,25),(x+drift*.48,end*.37),(x+drift*.71,end*.68),(x+drift,end)]
        for j,(a,b) in enumerate(zip(points,points[1:])):
            thick=max(.9,6.0-j*1.45)
            c.line([a,b],'#594d38',thick)
            c.line([(a[0]-1,a[1]),(b[0]-1,b[1])],'#938166',max(.65,thick*.30))
        a=points[2]; c.line([a,(a[0]+13,a[1]+23),(a[0]+20,a[1]+43)],'#75634b',1.1)
        b=points[3]; side=-1 if i%2 else 1
        c.line([b,(b[0]+side*12,b[1]+12),(b[0]+side*20,b[1]+25)],'#75634b',.85)


def moss_bank(c, material, seed):
    """Rock and sparse moss share one contour and support surface."""
    rim(c,material,seed,False)
    moss_texture(c,seed+6)


def stone_column(c,material,seed,shape='jointed'):
    """Independent natural rock columns with different profiles and materials."""
    w,h=c.size;rng=Random(seed)
    if shape=='jointed':
        left=[(.12,.97),(.10,.83),(.19,.71),(.17,.56),(.28,.40),(.22,.27),(.27,.13),(.35,.034)]
        right=[(.69,.04),(.76,.17),(.67,.30),(.77,.43),(.66,.56),(.79,.71),(.84,.87),(.92,.97)]
    elif shape=='stack':
        left=[(.075,.97),(.16,.85),(.14,.74),(.26,.66),(.24,.52),(.37,.43),(.35,.29),(.48,.24),(.49,.13),(.56,.08)]
        right=[(.61,.10),(.67,.24),(.68,.35),(.75,.42),(.73,.53),(.81,.66),(.82,.78),(.92,.90),(.93,.97)]
    elif shape=='stalagmite':
        left=[(.10,.97),(.19,.88),(.28,.78),(.35,.66),(.39,.50),(.43,.33),(.46,.20),(.49,.11),(.52,.09)]
        right=[(.55,.11),(.57,.20),(.59,.35),(.62,.51),(.66,.67),(.76,.81),(.88,.90),(.93,.97)]
    elif shape=='slender':
        left=[(.12,.97),(.21,.86),(.35,.71),(.33,.54),(.39,.38),(.31,.23),(.22,.13),(.18,.04)]
        right=[(.81,.04),(.74,.19),(.64,.36),(.68,.50),(.59,.62),(.74,.81),(.9,.97)]
    else:
        left=[(.08,.97),(.14,.85),(.22,.69),(.21,.52),(.31,.42),(.25,.25),(.18,.11),(.13,.04)]
        right=[(.83,.04),(.79,.18),(.68,.30),(.72,.42),(.66,.62),(.72,.78),(.86,.89),(.93,.97)]
    points=soften([(w*x,h*y) for x,y in left+right],True)
    rock(c,points,material,seed)
    if material=='limestone':
        d=Canvas(c.size,super_scale=c.s)
        for i in range(13):
            x=w*(.24+i*.04)+rng.uniform(-4,4);y=rng.uniform(h*.04,h*.22)
            length=rng.uniform(h*.35,h*.77);drift=rng.uniform(-w*.06,w*.06)
            pts=soften([(x,y),(x+drift*.2,y+length*.18),(x+drift*.4,y+length*.4),
                        (x+drift*.65,y+length*.73),(x+drift,y+length)])
            d.line(pts,tint(PALETTES[material][0],PALETTES[material][-1],rng.uniform(.2,.46)),rng.uniform(1.8,5.0))
        clipped(c,d,contour_mask(c,points))


def flowstone(c,seed,hanging):
    """Rounded calcite lobes. Each grows out of one continuous base."""
    w,h=c.size;rng=Random(seed)
    def xy(x,y):return (x,y if hanging else h-y)
    clusters=[(.20,.14,.56),(.35,.11,.31),(.49,.16,.83),(.67,.10,.47),(.80,.12,.65)]
    base=soften([xy(16,16),xy(w-16,16),xy(w-22,34),xy(w*.70,45),
                 xy(w*.36,38),xy(21,40)],True)
    c.poly(base,'#67786d',None)
    for center,width,height in clusters:
        x=w*center+rng.uniform(-8,8);r=w*width*.66;le=h*height*rng.uniform(.83,1.10)
        drift=rng.uniform(-9,9)
        pts=soften([xy(x-r,25),xy(x+r,25),xy(x+r*.90,le*.34),xy(x+r*.56,le*.62),
                    xy(x+drift+r*.28,le*.93),xy(x+drift,le),xy(x+drift-r*.28,le*.91),
                    xy(x-r*.67,le*.61),xy(x-r*.87,le*.33)],True)
        col=rng.choice(('#778e80','#839486','#9ba89a','#8c9e91','#687e73'))
        c.poly(pts,col,None)
        for j in range(3):
            frac=-.45+j*.34
            line=soften([xy(x+r*frac,31),xy(x+r*frac*.8,le*.39),
                         xy(x+drift*.6+r*frac*.5,le*.73),xy(x+drift+r*frac*.12,le*.90)])
            c.line(line,tint(col,'#c0c5ad',.40 if j<2 else .14),rng.uniform(.9,2.5))
        for j in range(3):
            y=le*(.32+j*.18)
            c.line([xy(x-r*.48,y),xy(x-r*.13,y+2),xy(x+r*.28,y-1)],tint(col,'#60756a',.32),.8)



@lru_cache(maxsize=9)
def tile_frame(material,density):
    """Seamless stone material. Interrupt joints instead of repeating stripes."""
    w,h=256,128;pal=PALETTES[material];rng=Random(921)
    c=Canvas((w,h),super_scale=2*density)
    texture=mottled_field((w,h),923,material,periodic=True)
    c.image.alpha_composite(texture.resize(c.image.size,Image.Resampling.BICUBIC))
    for j in range(9 if material=='granite' else 13):
        x,y=rng.uniform(0,w),rng.uniform(0,h)
        length=rng.uniform(24,101)
        rise=length*rng.uniform(-.8,.75) if material=='granite' else length*rng.uniform(-.18,.08)
        pts=[(x,y),(x+length*.23,y+rise*.21-2),(x+length*.54,y+rise*.50+3),
             (x+length*.79,y+rise*.79-1),(x+length,y+rise)]
        width=rng.uniform(.65,1.5)
        for dx in (-w,0,w):
            for dy in (-h,0,h):
                path=[(a+dx,b+dy) for a,b in pts]
                c.line(path,tint(pal[0],pal[4],.72),width)
                c.line([(a,b+1.4) for a,b in path[1:-1]],tint(pal[2],pal[-1],.26),.7)
                if j%3==1:
                    a,b=path[2]
                    c.line([(a,b),(a-5,b+7),(a-3,b+13)],tint(pal[0],pal[4],.60),.7)
    return c.image.resize((w*density,h*density),Image.Resampling.LANCZOS)


GROUPS = (
    ('granite_wall',(850,620),partial(face,material='granite',seed=7001),'backdrop'),
    ('slate_wall',(850,620),partial(face,material='slate',seed=7002),'backdrop'),
    ('wet_wall',(850,620),partial(face,material='wet',seed=7003),'backdrop'),
    ('deep_wall',(850,620),partial(face,material='deep',seed=7004),'backdrop'),
    ('granite_fissure',(900,580),partial(face,material='granite',seed=7011,aperture=True),'backdrop'),
    ('slate_fissure',(900,580),partial(face,material='slate',seed=7012,aperture=True,shape='wide'),'backdrop'),
    ('granite_cleft',(900,580),partial(face,material='granite',seed=7111,aperture=True,shape='cleft'),'backdrop'),
    ('slate_cavern_opening',(900,580),partial(face,material='slate',seed=7112,aperture=True,shape='chamber'),'backdrop'),
    ('granite_vault',(780,300),partial(rim,material='granite',seed=7021,roof=True),'foreground'),
    ('slate_vault',(780,300),partial(rim,material='slate',seed=7022,roof=True),'foreground'),
    ('wet_vault',(780,300),partial(rim,material='wet',seed=7023,roof=True),'foreground'),
    ('granite_overhang',(780,300),partial(rim,material='granite',seed=7121,roof=True),'foreground'),
    ('slate_overhang',(780,300),partial(rim,material='slate',seed=7122,roof=True),'foreground'),
    ('wet_overhang',(780,300),partial(rim,material='wet',seed=7123,roof=True),'foreground'),
    ('rock_buttress',(300,510),partial(buttress,material='granite',seed=7031),'backdrop'),
    ('slate_buttress',(300,510),partial(buttress,material='slate',seed=7032),'backdrop'),
    ('moss_shelf',(720,250),partial(moss_bank,material='granite',seed=7041),'foreground'),
    ('slate_shelf',(720,250),partial(rim,material='slate',seed=7042,roof=False),'foreground'),
    ('wet_shelf',(720,250),partial(rim,material='wet',seed=7043,roof=False),'foreground'),
    ('moss_ledge',(720,250),partial(moss_bank,material='granite',seed=7141),'foreground'),
    ('slate_ledge',(720,250),partial(rim,material='slate',seed=7142,roof=False),'foreground'),
    ('wet_ledge',(720,250),partial(rim,material='wet',seed=7143,roof=False),'foreground'),
    ('calcite_curtain',(240,200),partial(calcite,seed=7051),'backdrop'),
    ('calcite_floor',(240,200),partial(calcite,seed=7052,hanging=False),'backdrop'),
    ('quartz_seam',(280,135),partial(vein,seed=7061),'backdrop'),
    ('root_drape',(330,230),partial(roots,seed=7071),'backdrop'),
    ('granite_chamber',(900,580),partial(face,material='granite',seed=7301,aperture=True,shape='open'),'backdrop'),
    ('limestone_chamber',(900,580),partial(face,material='limestone',seed=7302,aperture=True,shape='open'),'backdrop'),
    ('limestone_wall',(850,620),partial(face,material='limestone',seed=7303),'backdrop'),
    ('granite_column',(300,510),partial(stone_column,material='granite',seed=7304),'backdrop'),
    ('slate_column',(300,510),partial(stone_column,material='slate',seed=7305,shape='slender'),'backdrop'),
    ('limestone_column',(300,510),partial(stone_column,material='limestone',seed=7306,shape='flow'),'backdrop'),
    ('flowstone_curtain',(240,200),partial(flowstone,seed=7307,hanging=True),'backdrop'),
    ('flowstone_floor',(240,200),partial(flowstone,seed=7308,hanging=False),'backdrop'),
    ('limestone_shelf',(720,250),partial(rim,material='limestone',seed=7309,roof=False),'foreground'),
    ('limestone_vault',(780,300),partial(rim,material='limestone',seed=7310,roof=True),'foreground'),
    ('granite_stack',(300,510),partial(stone_column,material='granite',seed=7311,shape='stack'),'backdrop'),
    ('slate_stack',(300,510),partial(stone_column,material='slate',seed=7312,shape='stack'),'backdrop'),
    ('limestone_stalagmite',(300,510),partial(stone_column,material='limestone',seed=7313,shape='stalagmite'),'backdrop'),
)
PREFIX='fantasy_cave_'
ART={PREFIX+n:flat_art(size,painter,'stone') for n,size,painter,role in GROUPS}
ROLES={PREFIX+n:role for n,size,painter,role in GROUPS}
for material in ('granite','slate','wet'):
    ART[PREFIX+material+'_tile']=PropArt((256,128),lambda m=material:(tile_frame(m,1),),'stone')
    ROLES[PREFIX+material+'_tile']='middle'
TARGETS=targets(ART)
SCENE_ASSETS={name:{'size':spec.size} for name,spec in ART.items()}


def source_frame(target,row,index,density=1):
    if row!='idle' or index!=0 or density not in (1,2,3):
        raise ValueError('Cave scenery has one idle frame')
    spec=ART[target]
    if target.endswith('_tile'):
        return tile_frame(target[len(PREFIX):-5],density),spec.size
    return spec.preview_frame(density),spec.size
