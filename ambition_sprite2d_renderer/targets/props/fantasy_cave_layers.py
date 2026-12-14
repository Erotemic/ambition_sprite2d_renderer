"""Natural mountain scenery. All surfaces are flat XY elevations."""
from functools import lru_cache, partial
from math import sin, cos, pi
from random import Random

from PIL import Image, ImageChops

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import clipped, contour_mask, tint


PALETTES = {
    'granite': ('#56564f', '#66645a', '#767065', '#80796b', '#494c48', '#908675'),
    'slate': ('#3c494b', '#48575a', '#536266', '#647175', '#344144', '#778183'),
    'wet': ('#354c4a', '#435b57', '#4c6660', '#59776c', '#2b413f', '#769082'),
    'deep': ('#263338', '#2e3a40', '#38444a', '#435158', '#202a30', '#536067'),
}


def rock(c, contour, material, seed):
    """Draw folded strata with continuous joints and small surface marks."""
    rng = Random(seed)
    w, h = c.size
    pal = PALETTES[material]
    c.poly(contour, pal[0], None)
    d = Canvas(c.size, super_scale=c.s)
    xs = [-36] + [w*i/19+rng.uniform(-.018,.018)*w for i in range(1,19)] + [w+36]
    phase = rng.uniform(0, 2*pi)
    rows = []
    y = -h*.40-80
    while y < h*1.40+80:
        row = []
        for x in xs:
            u = x/w
            fold = h*(.12*sin(u*4.4+phase)+.045*sin(u*11+phase*.8))
            dip = h*(u-.5)*(.34 if material=='slate' else -.16)
            row.append((x, y+fold+dip+rng.uniform(-5,5)))
        rows.append(row)
        y += rng.uniform(27, 64) if h<260 else rng.uniform(35, 89)
    for i,(a,b) in enumerate(zip(rows,rows[1:])):
        j=0
        while j < len(xs)-1:
            k=min(len(xs)-1,j+rng.choice((1,2,2,3,4)))
            col=rng.choice(pal[:4])
            poly=a[j:k+1]+b[j:k+1][::-1]
            d.poly(poly,col,None)
            top=a[j:k+1]+[(x,y+(b[t][1]-y)*.16) for t,(x,y) in reversed(list(enumerate(a[j:k+1],j)))]
            d.poly(top,tint(col,pal[-1],.34),None)
            # Broken surface planes follow the stone face, not a projected side.
            if k-j>=2:
                m=(j+k)//2
                xx,yy=a[m]; bot=b[m][1]
                d.poly([(xx,yy+4),b[k],b[m],(xx+(xs[k]-xx)*.23,yy+(bot-yy)*.42)],tint(col,pal[4],.16),None)
            if j:
                x,y=a[j]; x2,y2=b[j]
                d.line([(x,y),(x+rng.uniform(-8,8),(y+y2)*.5),(x2,y2)],tint(col,'#172526',.40),1.5)
            j=k
        d.line(a,tint(pal[4],'#192324',.31),1.7 if i%2 else 2.8)
        if i%3==0:
            d.line([(x,y+3) for x,y in a],tint(pal[-1],'#d6cdb6',.16),.9)
    for _ in range(max(5,int(w/70))):
        x=rng.uniform(10,w-10); y=rng.uniform(0,h*.8); le=rng.uniform(h*.12,h*.47)
        dx=rng.uniform(-.7,.6)*le
        pts=[(x,y),(x+dx*.27+5,y+le*.27),(x+dx*.56-4,y+le*.59),(x+dx,y+le)]
        d.line(pts,tint(pal[4],'#182220',.35),rng.uniform(1,2.4))
        d.line([(a+1.5,b) for a,b in pts],tint(pal[-1],pal[0],.48),.65)
    for _ in range(int(w*h/115)):
        x=rng.uniform(0,w); y=rng.uniform(0,h)
        length=rng.uniform(1,5); col=tint(rng.choice(pal),pal[-1],.23)
        d.line([(x,y),(x+length,y+length*.19)],col,rng.uniform(.45,.85))
    # Mineral stains follow fractures and taper into the rock surface.
    if material in ('wet','slate'):
        for i in range(max(4,int(w/62))):
            x=rng.uniform(16,w-16); y=rng.uniform(0,h*.66)
            le=rng.uniform(24,h*.34); a=rng.uniform(2,11)
            d.poly([(x-a,y),(x+a,y-3),(x+a*.38,y+le*.67),(x,y+le),
                    (x-a*.36,y+le*.51)], '#849f8f35' if material=='wet' else '#b8b2a12a',None)
            d.line([(x,y),(x-1,y+le*.42),(x+1,y+le*.82)],'#b0c1aa35',.85)
    clipped(c,d,contour_mask(c,contour))


def face(c, material, seed, aperture=False):
    w,h=c.size
    outline=[(w*.06,h*.13),(w*.17,18),(w*.32,27),(w*.47,14),(w*.70,25),(w*.90,h*.08),
             (w*.98,h*.23),(w*.89,h*.38),(w*.96,h*.52),(w*.86,h*.69),
             (w*.94,h*.90),(w*.81,h-15),(w*.66,h-18),(w*.35,h-14),
             (w*.11,h-21),(w*.035,h*.78),(w*.12,h*.58),(w*.03,h*.40),(w*.13,h*.29)]
    rock(c,outline,material,seed)
    if aperture:
        cut=[(w*.14,h*.38),(w*.23,h*.23),(w*.36,h*.19),(w*.47,h*.11),(w*.64,h*.17),
             (w*.77,h*.27),(w*.86,h*.44),(w*.77,h*.63),(w*.68,h*.78),(w*.54,h*.71),
             (w*.39,h*.85),(w*.23,h*.74),(w*.12,h*.53)]
        mask=c.image.getchannel('A'); d=Canvas(c.size,super_scale=c.s)
        d.line(cut+[cut[0]],tint(PALETTES[material][4],'#182527',.53),8)
        d.line(cut[7:]+cut[:1],tint(PALETTES[material][-1],'#c8c2ad',.19),2.4)
        clipped(c,d,mask)
        c.image.putalpha(ImageChops.subtract(c.image.getchannel('A'),contour_mask(c,cut)))


def rim(c, material, seed, roof):
    """Uneven roof or shelf silhouette, with tapered ends."""
    w,h=c.size; rng=Random(seed); phase=rng.uniform(0,2*pi)
    profile=[]
    for i in range(31):
        u=i/30
        a=.34+.19*sin(u*6.3+phase)+.10*sin(u*16+phase)+rng.uniform(-.035,.035)
        a=max(.13,min(.69,a)); a*=1-.77*abs(2*u-1)**7
        y=16+(h-32)*a if roof else h-16-(h-32)*a
        profile.append((16+(w-32)*u,y))
    contour=profile+[(w-16,14 if roof else h-14),(16,14 if roof else h-14)]
    rock(c,contour,material,seed+1)
    d=Canvas(c.size,super_scale=c.s)
    d.line(profile,tint(PALETTES[material][-1],PALETTES[material][0],.41),1.6)
    clipped(c,d,contour_mask(c,contour))


def buttress(c, material, seed):
    w,h=c.size
    outline=[(w*.13,h-15),(w*.18,h*.82),(w*.33,h*.64),(w*.24,h*.43),
             (w*.39,h*.23),(w*.32,17),(w*.64,13),(w*.66,h*.23),
             (w*.81,h*.43),(w*.68,h*.62),(w*.86,h*.83),(w*.91,h-15)]
    rock(c,outline,material,seed)


def calcite(c, seed, hanging=True):
    """Draw a group of attached mineral forms with a common rock base."""
    w,h=c.size;rng=Random(seed)
    def xy(x,y):return (x,y if hanging else h-y)
    # The short base joins the individual deposits into one mineral curtain.
    base=[xy(18,19),xy(w-18,19),xy(w-25,40),xy(w*.60,53),xy(w*.30,41),xy(22,35)]
    c.poly(base,'#526b62',None)
    for i in range(12):
        x=24+(w-48)*(i+.5)/12+rng.uniform(-5,5)
        r=rng.uniform(5,19); le=rng.uniform(h*.17,h*.85)
        if i in (1,5,9):le*=.54
        p=[xy(x-r,25),xy(x+r,25),xy(x+r*.66,le*.47),xy(x+r*.19,le),xy(x-2,le+5),xy(x-r*.36,le*.46)]
        col=rng.choice(('#82978a','#a7b1a0','#6d897f','#8caa9a','#647e75'))
        c.poly(p,col,None)
        c.line([xy(x-r*.40,32),xy(x-r*.25,le*.62),xy(x-1,le-1)],tint(col,'#c7ccba',.48),1.2)
        c.line([xy(x+r*.55,34),xy(x+r*.26,le*.58)],tint(col,'#344e48',.38),1.2)
        for v in range(40,int(le*.78),13):
            c.line([xy(x-r*.32,v),xy(x+r*.26,v+2)],tint(col,'#c1c9b6',.18),.75)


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
    w,h=c.size; rng=Random(seed+6); alpha=c.image.getchannel('A')
    d=Canvas(c.size,super_scale=c.s)
    # Find the rock crown for each tuft. Keep all marks within its silhouette.
    for i in range(145):
        x=rng.uniform(22,w-22); px=round(x*c.s)
        col=alpha.crop((px,0,px+1,alpha.height)).getbbox()
        if col is None: continue
        y=col[1]/c.s+rng.uniform(2,19)
        a=rng.uniform(2,9); b=rng.uniform(1,4)
        d.oval((x,y),a,b,rng.choice(('#59654c','#6e7859','#7b8462','#4d5b47')),None)
    clipped(c,d,alpha)


@lru_cache(maxsize=9)
def tile_frame(material,density):
    """Full-bleed reference texture. The same periodic strata meet at tile edges."""
    w,h=256,128; c=Canvas((w,h),super_scale=2*density)
    pal=PALETTES[material]; c.poly([(0,0),(w,0),(w,h),(0,h)],pal[0],None)
    rng=Random(901); xs=list(range(0,w+1,8)); rows=[]
    for j in range(-2,7):
        rows.append([(x,j*32+6*sin(2*pi*x/w)+3*cos(4*pi*x/w)) for x in xs])
    for j,(a,b) in enumerate(zip(rows,rows[1:])):
        color=pal[(j+2)%4]; c.poly(a+b[::-1],color,None)
        c.line(a,tint(pal[4],'#202a29',.30),2)
        c.line([(x,y+3) for x,y in a],tint(color,pal[-1],.42),1.5)
        for x in (32+(j%2)*28,120+(j%3)*14,216):
            v=j*32+6*sin(2*pi*x/w)+3*cos(4*pi*x/w)-64
            if 6<v<h-37: c.line([(x,v+5),(x+5,v+18),(x-3,v+31)],tint(pal[4],'#26302f',.22),1.25)
    for _ in range(220):
        x=rng.uniform(3,w-6); y=rng.uniform(3,h-3)
        c.line([(x,y),(x+2.5,y+.4)],tint(rng.choice(pal),pal[-1],.25),.6)
    im=c.image.resize((w*density,h*density),Image.Resampling.LANCZOS)
    im.putalpha(Image.new('L',im.size,255));return im


GROUPS = (
    ('granite_wall',(850,620),partial(face,material='granite',seed=7001),'backdrop'),
    ('slate_wall',(850,620),partial(face,material='slate',seed=7002),'backdrop'),
    ('wet_wall',(850,620),partial(face,material='wet',seed=7003),'backdrop'),
    ('deep_wall',(850,620),partial(face,material='deep',seed=7004),'backdrop'),
    ('granite_fissure',(900,580),partial(face,material='granite',seed=7011,aperture=True),'backdrop'),
    ('slate_fissure',(900,580),partial(face,material='slate',seed=7012,aperture=True),'backdrop'),
    ('granite_vault',(780,300),partial(rim,material='granite',seed=7021,roof=True),'foreground'),
    ('slate_vault',(780,300),partial(rim,material='slate',seed=7022,roof=True),'foreground'),
    ('wet_vault',(780,300),partial(rim,material='wet',seed=7023,roof=True),'foreground'),
    ('rock_buttress',(300,510),partial(buttress,material='granite',seed=7031),'backdrop'),
    ('slate_buttress',(300,510),partial(buttress,material='slate',seed=7032),'backdrop'),
    ('moss_shelf',(720,250),partial(moss_bank,material='granite',seed=7041),'foreground'),
    ('slate_shelf',(720,250),partial(rim,material='slate',seed=7042,roof=False),'foreground'),
    ('wet_shelf',(720,250),partial(rim,material='wet',seed=7043,roof=False),'foreground'),
    ('calcite_curtain',(240,200),partial(calcite,seed=7051),'backdrop'),
    ('calcite_floor',(240,200),partial(calcite,seed=7052,hanging=False),'backdrop'),
    ('quartz_seam',(280,135),partial(vein,seed=7061),'backdrop'),
    ('root_drape',(330,230),partial(roots,seed=7071),'backdrop'),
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
