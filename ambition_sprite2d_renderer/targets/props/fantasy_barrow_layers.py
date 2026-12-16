"""Frontal burial architecture and moor scenery for Fantasy.

No baked perspective, light cones, collision, or interactable grave goods.
Recesses, structural frames and silhouettes are independent spatial cards.
The two full-bleed masonry tiles can cover exact authored rectangles.
"""
from functools import lru_cache, partial
from math import cos, sin, pi
from random import Random
from PIL import Image

from ...authoring.common_draw import Canvas
from ._flat_scenery_art import flat_art, soft_art
from ._incidental_prop_art import PropArt, targets
from ._scenery_surface_art import clipped, contour_mask, tint


def rect(c,x,y,w,h,col):
    c.poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],col,None)


def block(c,x,y,w,h,rng,palette):
    """A worn frontal stone with separate bevel and fractured surface."""
    col=rng.choice(palette); k=min(4,w*.11,h*.16)
    pts=[(x+k,y),(x+w-k,y+rng.uniform(0,1.5)),(x+w,y+k),(x+w-.7,y+h-k),
         (x+w-k,y+h),(x+k,y+h-.5),(x,y+h-k),(x+.5,y+k)]
    c.poly(pts,col,None)
    c.line(pts[:3],tint(col,'#c2b59a',.24),max(.7,k*.45))
    c.line(pts[3:7],tint(col,'#201e1b',.34),max(.7,k*.44))
    if w>18 and h>12 and rng.random()<.67:
        u=x+rng.uniform(.22,.66)*w;v=y+rng.uniform(.22,.62)*h
        c.line([(u,v),(u+w*.16,v+h*.09),(u+w*.25,v+h*.04)],tint(col,'#342e29',.26),.65)
    for _ in range(int(w*h/140)):
        u=x+rng.uniform(k,w-k);v=y+rng.uniform(k,h-k)
        c.line([(u,v),(min(x+w-k,u+rng.uniform(1,4)),v+.25)],tint(col,'#b3a68d',.13),.6)


PALE=('#837969','#92836e','#766e60','#8d806e','#9b8c74','#6f695e')
DARK=('#54504a','#62584c','#514a40','#6d6252','#5b574d','#665b4d')


def tile(c,kind):
    w,h=c.size; rng=Random(501 if kind=='ashlar' else 503)
    rect(c,0,0,w,h,'#38342e' if kind=='ashlar' else '#312d29')
    for row,y in enumerate(range(0,h,16)):
        widths=((31,55,42),(53,24,51),(37,49,42),(23,43,62))[row%4]
        x=0
        for a in widths:
            block(c,x+1,y+1,a-2,14,rng,PALE if kind=='ashlar' else DARK);x+=a


@lru_cache(maxsize=6)
def tile_frame(kind,density):
    c=Canvas((128,64),super_scale=3*density);tile(c,kind)
    im=c.image.resize((128*density,64*density),Image.Resampling.LANCZOS)
    im.putalpha(Image.new('L',im.size,255));return im


def arch_shape(cx,spring,rx,ry,bottom):
    return [(cx-rx,bottom),(cx-rx,spring)]+[(cx+rx*cos(pi+i*pi/40),spring+ry*sin(pi+i*pi/40)) for i in range(41)]+[(cx+rx,bottom)]


def recess(c,kind):
    """Blind burial bay, carved into a wall. No opening to another room."""
    w,h=c.size;rng=Random(552 if kind=='family' else 553)
    cx=w/2;spring=h*.40;rx=w*.37;ry=h*.29;bottom=h-18
    outer=arch_shape(cx,spring,rx+15,ry+13,bottom+5)
    c.poly(outer,'#494039',None)
    c.poly(arch_shape(cx,spring,rx,ry,bottom),'#211e1b',None)
    c.poly(arch_shape(cx,spring+5,rx-12,ry-8,bottom-7),'#37302a',None)
    for y in range(round(spring+6),round(bottom-12),20):
        c.line([(cx-rx+15,y),(cx+rx-15,y+1)],'#453c32',1)
    for i in range(11):
        a=pi+i*pi/11+.018;b=pi+(i+1)*pi/11-.018
        pts=[(cx+(rx+15)*cos(a),spring+(ry+13)*sin(a)),(cx+(rx+15)*cos(b),spring+(ry+13)*sin(b)),(cx+rx*cos(b),spring+ry*sin(b)),(cx+rx*cos(a),spring+ry*sin(a))]
        col=rng.choice(PALE);c.poly(pts,col,None);c.line(pts[:2],tint(col,'#e0d2b4',.2),1.3)
    for side in (-1,1):
        x=cx+side*rx-(15 if side==-1 else 0)
        for y in range(round(spring),round(bottom-12),24):
            block(c,x+1,y,14,min(22,bottom-y),rng,PALE)
    # Horizontal carved relief bands, not loose treasure or a false doorway.
    for i in range(2 if kind=='family' else 3):
        y=bottom-30-i*27; width=rx*1.55
        rect(c,cx-width/2,y,width,14,'#716454');rect(c,cx-width/2,y,width,2,'#aa977a')
        for j in range(4):
            x=cx-width*.38+j*width*.25
            c.poly([(x,y+3),(x+4,y+7),(x,y+11),(x-4,y+7)],'#4a4035',None)
    rect(c,cx-rx-17,bottom-4,2*rx+34,10,'#756958')


def pier(c,kind):
    w,h=c.size;rng=Random(611 if kind=='rough' else 613)
    x=w*.26; bw=w*.48
    rect(c,x-2,17,bw+4,h-34,'#3a342d')
    for i,y in enumerate(range(25,h-30,32)):
        block(c,x+rng.uniform(-3,2),y,bw+rng.uniform(-3,3),min(30,h-22-y),rng,PALE if kind=='royal' else DARK)
    for y in (12,h-29):
        block(c,w*.13,y,w*.74,15,rng,PALE)
        c.line([(w*.17,y+3),(w*.83,y+3)],'#ae9d80',1.4)
    if kind=='royal':
        c.line([(w*.40,34),(w*.40,h-37)],'#a09179',2)
        c.line([(w*.62,34),(w*.62,h-37)],'#54483b',2)


def rock_fringe(c,kind):
    """Independent broken ledge or hanging roof edge, with integral roots."""
    w,h=c.size;rng=Random(650 if kind=='floor' else 651)
    top=kind=='ceiling'
    xs=[12+(w-24)*i/42 for i in range(43)]
    ys=[h*.47+15*sin(x*.023)+7*sin(x*.071)+rng.uniform(-9,9) for x in xs]
    # Ease free ends into the surrounding elevation, avoiding straight card walls.
    end_y=16 if top else h-16
    ys=[y+(end_y-y)*abs(2*(x-12)/(w-24)-1)**8 for x,y in zip(xs,ys)]
    outline=list(zip(xs,ys))+[(w-12,12 if top else h-12),(12,12 if top else h-12)]
    c.poly(outline,'#403c35',None)
    d=Canvas(c.size,super_scale=c.s)
    for i in range(100):
        x=rng.uniform(13,w-13);y=rng.uniform(12,h-12);a=rng.uniform(14,60);b=rng.uniform(8,27)
        col=rng.choice(('#595147','#655b4e','#4b453d','#746655','#514a40'))
        d.poly([(x-a,y),(x-a*.6,y-b),(x+a*.37,y-b*.75),(x+a,y),(x+a*.5,y+b),(x-a*.4,y+b*.65)],col,None)
        d.line([(x-a,y),(x-a*.6,y-b),(x+a*.37,y-b*.75)],tint(col,'#a9967a',.25),1.3)
    clipped(c,d,contour_mask(c,outline))
    if top:
        for i in (7,14,28,34):
            x=xs[i];y=ys[i]-5; n=rng.uniform(12,30)
            pts=[(x,y),(x+3,y+n*.4),(x-5,y+n*.75),(x-2,y+n)]
            c.line(pts,'#66513b',2.8);c.line([pts[1],(x+12,y+n*.7)],'#66513b',1.1)
    else:
        for i in range(2,42,3):
            x=xs[i];y=ys[i]+3
            c.line([(x-8,y+1),(x,y-2),(x+9,y+2)],'#686c48',3)


def hanging_roots(c):
    w,h=c.size;rng=Random(694)
    for i in range(15):
        x=rng.uniform(32,w-32);y=12+rng.uniform(0,14);length=rng.uniform(20,h-30)
        pts=[(x,y),(x+rng.uniform(-6,6),y+length*.35),(x+rng.uniform(-10,10),y+length*.68),(x+rng.uniform(-12,12),y+length)]
        c.line(pts,'#64513d',rng.uniform(1.3,3.3))
        c.line([pts[1],(pts[1][0]+rng.uniform(-14,14),pts[1][1]+length*.3)],'#80694c',.85)


def standing_group(c):
    w,h=c.size;rng=Random(712)
    for x,bw,ht in ((w*.17,34,71),(w*.41,46,110),(w*.66,29,85),(w*.86,38,63)):
        base=h-16; pts=[(x-bw*.53,base),(x-bw*.42,base-ht*.71),(x-bw*.23,base-ht),(x+bw*.29,base-ht*.94),(x+bw*.47,base-ht*.45),(x+bw*.54,base)]
        c.poly(pts,'#767b68',None);c.poly([pts[1],pts[2],(x,base-ht*.68),(x+bw*.08,base),pts[0]],'#969785',None)
        for _ in range(6):
            u=x+rng.uniform(-bw*.26,bw*.26);v=base-rng.uniform(5,ht*.63);c.line([(u,v),(u+3,v+4)],'#69774f',2)


def moor_bank(c,kind):
    w,h=c.size;rng=Random(731 if kind=='bank' else 732)
    xs=[14+(w-28)*i/90 for i in range(91)]
    ys=[h*(.42+.075*sin(x*.021)+.055*sin(x*.051))+h*.19*abs(2*x/w-1)**6 for x in xs]
    outline=list(zip(xs,ys))+[(w-14,h-12),(14,h-12)]
    c.poly(outline,'#777358',None); d=Canvas(c.size,super_scale=c.s)
    for i,col in enumerate(('#645b47','#82745a','#6e644e')):
        d.poly([(x,y+9+i*23+4*sin(x*.04+i)) for x,y in zip(xs,ys)]+[(w-14,h-12),(14,h-12)],col,None)
    clipped(c,d,contour_mask(c,outline)); c.line(list(zip(xs,ys)),'#636e48',7)
    if kind=='bank':
        for i in range(3,88):
            x=xs[i];y=ys[i]+1
            for _ in range(3):
                u=rng.uniform(-8,8);v=rng.uniform(4,14);c.line([(x,y),(x+u*.5,y-v*.6),(x+u,y-v)],rng.choice(('#899259','#a5aa70','#68774a')),1.1)
            if i%5==0:
                c.oval((x,y-6),8,4,'#76657c',None);c.disk((x+3,y-9),2.2,'#a38c9c',None)


def earth_profile(c, mound=False, *, mound_offset=0):
    """The moor terrain reference has a continuous grassy crest, not steps.

    The mound profile follows the authored rise, plateau and descent.
    """
    w,h=c.size; rng=Random(811 if mound else 812)
    def crown(x):
        return 96-96*max(0,min(1,(x-mound_offset)/256,(mound_offset+768-x)/256)) if mound else 0
    xs=list(range(0,w+1,4));crest=[(x,crown(x)) for x in xs]
    shape=crest+[(w,h),(0,h)]
    c.poly(shape,'#786b50',None)
    d=Canvas(c.size,super_scale=c.s)
    for i,col in enumerate(('#88785b','#6a6149','#8d7c5e','#75684f')):
        d.poly([(x,y+12+i*23+4*sin(x*.035+i)) for x,y in crest]+[(w,h),(0,h)],col,None)
    for _ in range(round(w*.47) if mound else 70):
        x=rng.uniform(0,w);y=crown(x)+rng.uniform(12,max(13,h-crown(x)))
        a=rng.uniform(2,11);b=a*rng.uniform(.25,.65)
        d.poly([(x-a,y),(x-a*.4,y-b),(x+a*.6,y-b*.5),(x+a,y),(x,y+b*.6)],rng.choice(('#8d866c','#9c9277','#675e49')),None)
    d.line(crest,'#526146',10);d.line([(x,y+3) for x,y in crest],'#8b975b',3)
    clipped(c,d,contour_mask(c,shape))


@lru_cache(maxsize=6)
def earth_frame(mound,density):
    size=(768,224) if mound else (128,64);c=Canvas(size,super_scale=3*density)
    earth_profile(c,mound);return c.image.resize(tuple(v*density for v in size),Image.Resampling.LANCZOS)


@lru_cache(maxsize=3)
def moor_ground_profile_frame(density):
    # Room-local x=1152..2800, top y=-544, foot y=-768. The two authored
    # SurfaceChains rise from x=1600 to 1856 and descend from 2112 to 2368.
    size=(1648,224);c=Canvas(size,super_scale=3*density)
    earth_profile(c,True,mound_offset=448)
    return c.image.resize(tuple(v*density for v in size),Image.Resampling.LANCZOS)


def entrance_hillside(c):
    """One grass-covered embankment behind the entrance and rising path.

    Frontal scenic elevation: the separate play-plane reference still owns
    the walkable slope. The original portal is placed in front of this bank.
    """
    w,h=c.size; rng=Random(814)
    from ._scenery_surface_art import curve
    knots=[(14,204),(54,175),(104,119),(156,78),(204,60),(265,57),
           (340,51),(418,39),(500,28),(594,23),(690,31),(784,41),
           (879,66),(954,123),(1010,202)]
    crest=curve(knots)
    crest=[(max(14,min(w-14,x)),max(14,min(h-18,y))) for x,y in crest]
    shape=crest+[(w-14,h-12),(14,h-12)]
    c.poly(shape,'#737c52',None);d=Canvas(c.size,super_scale=c.s)
    # Long muted turf facets, never a second standalone rounded mound.
    for i,col in enumerate(('#858c5d','#68754b','#7a8054','#69734b')):
        top=[(x,y+10+i*34+8*sin(x*.017+i)+4*sin(x*.041)) for x,y in crest]
        d.poly(top+[(w-14,h-12),(14,h-12)],col,None)
    for i in range(240):
        x=rng.uniform(18,w-18);y=rng.uniform(18,h-14);a=rng.uniform(2,9);b=rng.uniform(1,4)
        d.poly([(x-a,y),(x-a*.35,y-b),(x+a*.65,y-b*.6),(x+a,y),(x,y+b*.7)],rng.choice(('#82905b','#909666','#67734c','#747e53')),None)
    for i in range(2,len(crest)-2,4):
        x,y=crest[i]
        d.line([(x-2,y+7),(x-5,y+3),(x-4,y+1)],'#929c63',1.2)
        if rng.random()<.44:
            d.line([(x+1,y+8),(x+4,y+3),(x+4,y+1)],'#a1a56d',.9)
    clipped(c,d,contour_mask(c,shape));c.line(crest,'#596a46',4)


def rear_bedrock(c):
    """Broad, weathered strata for the masonry-to-earth transition."""
    w,h=c.size;rng=Random(891)
    xs=[14+(w-28)*i/65 for i in range(66)]
    crest=[(x,18+17*sin(x*.021)+10*sin(x*.053)+30*abs(2*x/w-1)**6) for x in xs]
    crest=[(x,max(12,y)) for x,y in crest]
    shape=crest+[(w-14,h-14),(14,h-14)]
    c.poly(shape,'#4e4840',None);d=Canvas(c.size,super_scale=c.s)
    for i,col in enumerate(('#5f5448','#6b5d4d','#514a40','#766651','#48423a')):
        top=[(x,y+i*48+12*sin(x*.013+i)+4*sin(x*.055)) for x,y in crest]
        d.poly(top+[(w-14,h-14),(14,h-14)],col,None)
        d.line(top,'#766a57',1.5)
    for _ in range(90):
        x=rng.uniform(18,w-18);y=rng.uniform(20,h-20);a=rng.uniform(7,45);b=rng.uniform(4,18)
        col=rng.choice(('#5e5549','#776854','#4d473d','#685d4d'))
        d.poly([(x-a,y),(x-a*.3,y-b),(x+a*.7,y-b*.55),(x+a,y),(x+a*.3,y+b),(x-a*.4,y+b*.55)],col,None)
    clipped(c,d,contour_mask(c,shape))


GROUPS=(
 ('bedrock',(720,300),rear_bedrock,'backdrop'),
 ('family_bay',(220,246),partial(recess,kind='family'),'backdrop'),
 ('royal_bay',(264,300),partial(recess,kind='royal'),'backdrop'),
 ('rough_pier',(82,320),partial(pier,kind='rough'),'backdrop'),
 ('royal_pier',(94,352),partial(pier,kind='royal'),'backdrop'),
 ('broken_floor',(640,128),partial(rock_fringe,kind='floor'),'foreground'),
 ('broken_roof',(640,128),partial(rock_fringe,kind='ceiling'),'foreground'),
 ('roof_roots',(320,108),hanging_roots,'backdrop'),
 ('standing_stones',(312,150),standing_group,'backdrop'),
 ('moor_verge',(640,140),partial(moor_bank,kind='bank'),'foreground'),
 ('moor_ridge',(960,250),partial(moor_bank,kind='ridge'),'backdrop'),
 ('entrance_hillside',(1024,240),entrance_hillside,'backdrop'),
)
ART={'fantasy_barrow_'+name:flat_art(size,paint,'stone' if not name.startswith('moor') else 'soil') for name,size,paint,role in GROUPS}
ROLES={'fantasy_barrow_'+name:role for name,size,paint,role in GROUPS}
for kind in ('ashlar','rubble'):
    name='fantasy_barrow_'+kind+'_tile'; ART[name]=PropArt((128,64),lambda kind=kind:(tile_frame(kind,1),),'stone');ROLES[name]='middle'
ART['fantasy_barrow_moor_ground_tile']=PropArt((128,64),lambda:(earth_frame(False,1),),'soil')
ART['fantasy_barrow_moor_mound']=PropArt((768,224),lambda:(earth_frame(True,1),),'soil')
ROLES.update({'fantasy_barrow_moor_ground_tile':'middle','fantasy_barrow_moor_mound':'middle'})
ART['fantasy_barrow_moor_ground_profile']=PropArt((1648,224),lambda:(moor_ground_profile_frame(1),),'soil')
ROLES['fantasy_barrow_moor_ground_profile']='middle'
ART['fantasy_barrow_bedrock_soft'] = soft_art(ART['fantasy_barrow_bedrock'], 8)
ROLES['fantasy_barrow_bedrock_soft'] = 'backdrop'
TARGETS=targets(ART)
# Scene Composer uses this adapter for full-bleed tiles as well as padded cards.
SCENE_ASSETS={name:{'size':spec.size} for name,spec in ART.items()}

def source_frame(target,row,index,density=1):
    if row!='idle' or index!=0 or density not in (1,2,3): raise ValueError('Barrow scenery has one static idle frame')
    spec=ART[target]
    if target in ('fantasy_barrow_moor_ground_tile','fantasy_barrow_moor_mound'):
        return earth_frame(target.endswith('_mound'),density),spec.size
    if target=='fantasy_barrow_moor_ground_profile':
        return moor_ground_profile_frame(density),spec.size
    if target.endswith('_tile'):
        return tile_frame(target.split('_')[-2],density),spec.size
    return spec.preview_frame(density),spec.size
